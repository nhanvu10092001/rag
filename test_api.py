import requests
import time

base_url = "http://localhost:8000"

def test_api():
    print("Testing models endpoint...")
    try:
        r = requests.get(f"{base_url}/chatbot/models")
        print(f"Status: {r.status_code}")
        if r.status_code == 401:
            print("Requires auth, let's login first")
            r_login = requests.post(f"{base_url}/auth/login", json={"username": "testadmin", "password": "password"})
            if r_login.status_code == 200:
                token = r_login.json()["access_token"]
                headers = {"Authorization": f"Bearer {token}"}
                
                # Check threads
                print("Testing threads list...")
                r_threads = requests.get(f"{base_url}/chatbot/threads", headers=headers)
                print(f"Threads: {r_threads.status_code}")
                
                # Create thread
                print("Creating thread...")
                r_create = requests.post(f"{base_url}/chatbot/threads", json={"title": "Test RAG-3"}, headers=headers)
                print(f"Create thread: {r_create.status_code}")
                
                if r_create.status_code == 200:
                    thread_id = r_create.json()["thread_id"]
                    print(f"Thread ID: {thread_id}")
                    
                    # Upload file
                    print("Uploading test file...")
                    with open("test_doc.txt", "rb") as f:
                        r_upload = requests.post(
                            f"{base_url}/chatbot/threads/{thread_id}/files", 
                            headers=headers,
                            files={"file": ("test_doc.txt", f, "text/plain")}
                        )
                    print(f"Upload: {r_upload.status_code}, {r_upload.text}")
                    
                    if r_upload.status_code == 200:
                        # Poll for status
                        for _ in range(5):
                            r_files = requests.get(f"{base_url}/chatbot/threads/{thread_id}/files", headers=headers)
                            files = r_files.json()
                            print(f"Files state: {files}")
                            if files and files[0].get("indexing_status") not in ["pending", "indexing"]:
                                break
                            time.sleep(2)
            else:
                print(f"Login failed: {r_login.status_code}")
        else:
            print(f"Response: {r.text}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_api()
