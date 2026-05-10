"""AI-7: Vision analysis tool for the Chat Agent.

Allows the agent to analyze uploaded images in a thread using GPT-4o Vision,
providing direct visual understanding during conversation.
"""

import base64
import json
from typing import Optional

import aiohttp
from langchain_core.tools import BaseTool
from pydantic import Field
from logs import logger


class VisionAnalysisTool(BaseTool):
    """Analyze an uploaded image in the current thread using GPT-4o Vision.

    The agent calls this tool when a user asks about the contents of an
    uploaded image.  It downloads the image from S3 (via presigned URL),
    sends it to GPT-4o Vision, and returns a textual analysis.
    """

    name: str = "analyze_image"
    description: str = (
        "Analyze an uploaded image in the current chat thread. "
        "Use this when the user asks about what an image contains, "
        "requests OCR on an image, or wants visual information extracted. "
        "Provide the file_name of the image to analyze and an optional question."
    )

    # Injected at construction time — not exposed as tool parameters
    api_key: str = Field(exclude=True, default="")
    thread_id: str = Field(exclude=True, default="")
    image_files: dict = Field(exclude=True, default_factory=dict)  # {file_name: s3_path}

    class Config:
        arbitrary_types_allowed = True

    def _run(self, file_name: str, question: str = "Describe this image in detail") -> str:
        """Sync fallback — not used by our async agent."""
        raise NotImplementedError("Use async version")

    async def _arun(self, file_name: str, question: str = "Describe this image in detail") -> str:
        """Analyze an image by file name.

        Args:
            file_name: Name of the uploaded image file to analyze.
            question: What to ask about the image (default: general description).
        """
        try:
            # Find the image in thread files
            s3_path = self.image_files.get(file_name)
            if not s3_path:
                # Try fuzzy match
                for fn, path in self.image_files.items():
                    if file_name.lower() in fn.lower() or fn.lower() in file_name.lower():
                        s3_path = path
                        file_name = fn
                        break

            if not s3_path:
                available = list(self.image_files.keys())
                return json.dumps({
                    "status": "error",
                    "error": f"Image '{file_name}' not found in thread. Available images: {available}",
                })

            # Generate presigned URL and download
            from misc import s3_client
            from const import FS_BUCKET

            presigned_url = s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": FS_BUCKET, "Key": s3_path},
                ExpiresIn=600,
            )

            async with aiohttp.ClientSession() as session:
                async with session.get(presigned_url) as response:
                    if response.status != 200:
                        return json.dumps({
                            "status": "error",
                            "error": f"Failed to download image: HTTP {response.status}",
                        })
                    image_bytes = await response.read()

            # Determine MIME type
            ext = file_name.rsplit(".", 1)[-1].lower() if "." in file_name else "png"
            mime_map = {"jpg": "jpeg", "jpeg": "jpeg", "png": "png", "gif": "gif", "webp": "webp"}
            mime_type = f"image/{mime_map.get(ext, 'png')}"

            base64_image = base64.b64encode(image_bytes).decode("utf-8")

            # Call GPT-4o Vision
            from openai import AsyncOpenAI

            client = AsyncOpenAI(api_key=self.api_key)
            vision_response = await client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": question},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:{mime_type};base64,{base64_image}",
                                },
                            },
                        ],
                    }
                ],
                max_tokens=1000,
            )

            analysis = vision_response.choices[0].message.content
            logger.info(f"Vision analysis completed for '{file_name}'")

            return json.dumps({
                "status": "success",
                "file_name": file_name,
                "analysis": analysis,
            }, ensure_ascii=False)

        except Exception as e:
            logger.error(f"Vision analysis error for '{file_name}': {e}")
            return json.dumps({"status": "error", "error": str(e)})
