import os
import aiohttp
import tempfile
from openai import AsyncOpenAI
import base64
from logs import logger

async def process_media_for_rag(file_url: str, file_name: str, api_key: str) -> str:
    """
    Downloads media, processes it via OpenAI (Vision/Whisper), and saves the 
    resulting text to a temporary local text file. Returns the path to the text file.
    If the file is not media, returns None.
    """
    ext = file_name.split('.')[-1].lower()
    
    is_image = ext in ['png', 'jpg', 'jpeg', 'gif', 'webp']
    is_audio = ext in ['mp3', 'wav', 'ogg', 'm4a', 'mp4']
    
    if not (is_image or is_audio):
        return None
        
    client = AsyncOpenAI(api_key=api_key)
    
    async with aiohttp.ClientSession() as session:
        async with session.get(file_url) as response:
            if response.status != 200:
                raise Exception(f"Failed to download media file from URL: {response.status}")
            file_bytes = await response.read()

    extracted_text = ""
    
    try:
        if is_image:
            logger.info(f"Processing image {file_name} with GPT-4o Vision")
            base64_image = base64.b64encode(file_bytes).decode('utf-8')
            mime_type = f"image/{'jpeg' if ext == 'jpg' else ext}"
            
            response = await client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "Please transcribe any text in this image, and provide a detailed description of what the image contains."},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:{mime_type};base64,{base64_image}"
                                }
                            }
                        ]
                    }
                ],
            )
            extracted_text = response.choices[0].message.content
            
        elif is_audio:
            logger.info(f"Processing audio {file_name} with Whisper")
            with tempfile.NamedTemporaryFile(suffix=f".{ext}", delete=False) as temp_audio:
                temp_audio.write(file_bytes)
                temp_audio_path = temp_audio.name
            
            try:
                with open(temp_audio_path, "rb") as audio_file:
                    transcript = await client.audio.transcriptions.create(
                        model="whisper-1", 
                        file=audio_file
                    )
                extracted_text = transcript.text
            finally:
                os.remove(temp_audio_path)
                
        # Write extracted text to a temporary text file
        temp_txt = tempfile.NamedTemporaryFile(suffix=".txt", delete=False, mode='w', encoding='utf-8')
        temp_txt.write(f"Original File: {file_name}\n\n")
        temp_txt.write(extracted_text)
        temp_txt_path = temp_txt.name
        temp_txt.close()
        
        return temp_txt_path
        
    except Exception as e:
        logger.error(f"Error processing media {file_name}: {e}")
        raise
