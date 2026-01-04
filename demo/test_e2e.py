import asyncio
import websockets
import json
import urllib.request
import sys
import urllib.parse

def check_http_config():
    url = "http://localhost:3000/config"
    print(f"Testing HTTP endpoint: {url}")
    try:
        with urllib.request.urlopen(url) as response:
            if response.status == 200:
                data = json.loads(response.read().decode())
                print("✅ HTTP /config: OK")
                print(f"   Available Voices: {len(data.get('voices', []))}")
                print(f"   Default Voice: {data.get('default_voice')}")
                return data
            else:
                print(f"❌ HTTP /config: Failed with status {response.status}")
                return None
    except Exception as e:
        print(f"❌ HTTP /config: Connection failed ({e})")
        return None

async def test_websocket_stream(voice, description="Standard Stream"):
    if not voice:
        print("⚠️ No voice specified, using backend default fallback")
        voice = ""
    
    params = {
        "text": f"Testing {description}. VibeVoice is operational.",
        "cfg": "1.5",
        "steps": "4",
        "voice": voice
    }
    query_string = urllib.parse.urlencode(params)
    uri = f"ws://localhost:3000/stream?{query_string}"
    
    print(f"\n--- Test Case: {description} ---")
    print(f"Endpoint: {uri}")
    
    try:
        async with websockets.connect(uri) as websocket:
            print("✅ WebSocket: Connected")
            
            chunks = 0
            total_bytes = 0
            has_error = False
            
            async for message in websocket:
                if isinstance(message, str):
                    try:
                        data = json.loads(message)
                        event = data.get('event')
                        if event == 'backend_stream_complete':
                            print("✅ WebSocket: Stream Complete Signal Received")
                            break
                        elif event == 'generation_error':
                            print(f"❌ WebSocket: Generation Error - {data.get('data', {}).get('message')}")
                            has_error = True
                        elif event == 'backend_error':
                             print(f"❌ WebSocket: Backend Error - {data.get('data', {}).get('message')}")
                             has_error = True
                        elif event == 'backend_busy':
                             print(f"⚠️ WebSocket: Backend Busy - {data.get('data', {}).get('message')}")
                             # Busy is a valid response in some cases, but for this single-user test it implies concurrency issues or leftover state
                             has_error = True 
                    except:
                        pass
                elif isinstance(message, bytes):
                    chunks += 1
                    total_bytes += len(message)
                    if chunks == 1:
                        print("✅ WebSocket: First Audio Chunk Received")
                    if chunks % 50 == 0:
                        print(f"   Received {chunks} chunks...")

            print(f"   Total Chunks: {chunks}")
            print(f"   Total Audio Bytes: {total_bytes}")
            
            if chunks > 0 and not has_error:
                print("✅ TEST PASSED")
                return True
            else:
                print("❌ TEST FAILED")
                return False

    except Exception as e:
        print(f"❌ WebSocket: Connection Failed ({e})")
        return False

async def main():
    print("=== VibeVoice Full System Test ===\n")
    config = check_http_config()
    
    if not config:
        print("❌ CRITICAL: Config endpoint failed. Aborting.")
        sys.exit(1)

    default_voice = config.get('default_voice')
    voices = config.get('voices', [])
    
    # 1. Test Default Voice
    await asyncio.sleep(1)
    if not await test_websocket_stream(default_voice, "Default Voice"):
        sys.exit(1)

    # 2. Test a specific English voice if available (Persona check)
    english_voices = [v for v in voices if v.startswith('en-')]
    if english_voices:
        target_voice = english_voices[0]
        # Pick a different one if possible
        if len(english_voices) > 1 and english_voices[0] == default_voice:
            target_voice = english_voices[1]
            
        await asyncio.sleep(2) # Give server a moment to cleanup
        if not await test_websocket_stream(target_voice, f"English Persona ({target_voice})"):
            sys.exit(1)
    
    print("\n=== All System Tests Passed Successfully ===")

if __name__ == "__main__":
    asyncio.run(main())
