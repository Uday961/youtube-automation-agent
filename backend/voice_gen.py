import os
import asyncio
import edge_tts
from pathlib import Path
from backend.config import CACHE_DIR

# Common natural edge-tts voices and premium alternatives
VOICES = {
    "Male (US)": "en-US-GuyNeural",
    "Female (US)": "en-US-AriaNeural",
    "Male (UK)": "en-GB-RyanNeural",
    "Female (UK)": "en-GB-SoniaNeural",
    "Female (AU)": "en-AU-NatashaNeural",
    "Male (IN)": "en-IN-PrabhatNeural",
    "Female (IN)": "en-IN-NeerjaNeural",
    "Male (Telugu)": "te-IN-MohanNeural",
    "Female (Telugu)": "te-IN-ShrutiNeural",
    
    # Premium Realistic Human Voices (OpenAI & ElevenLabs)
    "OpenAI Male (Onyx)": "openai:onyx",
    "OpenAI Unisex (Alloy)": "openai:alloy",
    "OpenAI Female (Nova)": "openai:nova",
    "OpenAI Female (Shimmer)": "openai:shimmer",
    "ElevenLabs Male (Adam)": "elevenlabs:pNInz6obpgq5paNs9Wky",
    "ElevenLabs Female (Rachel)": "elevenlabs:21m00Tcm4TlvDq8ikWAM",
    "ElevenLabs Male (Antoni)": "elevenlabs:ErXwobaYiN019PkySvjV",
    "ElevenLabs Female (Emily)": "elevenlabs:LcfcDJNQAac5nj8gcgdu"
}

async def generate_segment_audio_async(text: str, voice: str, output_path: str):
    """Generates a TTS audio file using edge-tts asynchronously."""
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_path)

def generate_segment_audio(text: str, voice: str, filename: str) -> str:
    """Generates audio file using edge-tts, OpenAI, or ElevenLabs depending on selection and API keys."""
    from backend.config import load_settings
    settings = load_settings()
    output_path = str(CACHE_DIR / filename)

    if voice.startswith("openai:"):
        openai_key = settings.get("openai_api_key", "").strip()
        if not openai_key:
            print("OpenAI key not configured for premium voice. Falling back to edge-tts.")
            voice = "en-US-GuyNeural"
        else:
            voice_name = voice.split(":")[1]
            try:
                import requests
                headers = {
                    "Authorization": f"Bearer {openai_key}",
                    "Content-Type": "application/json"
                }
                data = {
                    "model": "tts-1",
                    "input": text,
                    "voice": voice_name
                }
                response = requests.post("https://api.openai.com/v1/audio/speech", headers=headers, json=data, timeout=30)
                if response.status_code == 200:
                    with open(output_path, "wb") as f:
                        f.write(response.content)
                    return output_path
                else:
                    print(f"OpenAI TTS error: {response.text}. Falling back to edge-tts.")
                    voice = "en-US-GuyNeural"
            except Exception as e:
                print(f"Exception during OpenAI TTS: {e}. Falling back to edge-tts.")
                voice = "en-US-GuyNeural"

    if voice.startswith("elevenlabs:"):
        el_key = settings.get("elevenlabs_api_key", "").strip()
        if not el_key:
            print("ElevenLabs key not configured for premium voice. Falling back to edge-tts.")
            voice = "en-US-GuyNeural"
        else:
            voice_id = voice.split(":")[1]
            try:
                import requests
                headers = {
                    "xi-api-key": el_key,
                    "Content-Type": "application/json",
                    "accept": "audio/mpeg"
                }
                # Use multilingual v2 model as standard (since monolingual v1 is deprecated)
                model_id = "eleven_multilingual_v2"
                
                data = {
                    "text": text,
                    "model_id": model_id,
                    "voice_settings": {
                        "stability": 0.5,
                        "similarity_boost": 0.75
                    }
                }
                response = requests.post(f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}", headers=headers, json=data, timeout=30)
                if response.status_code == 200:
                    with open(output_path, "wb") as f:
                        f.write(response.content)
                    return output_path
                else:
                    print(f"ElevenLabs TTS error: {response.text}. Falling back to edge-tts.")
                    voice = "en-US-GuyNeural"
            except Exception as e:
                print(f"Exception during ElevenLabs TTS: {e}. Falling back to edge-tts.")
                voice = "en-US-GuyNeural"

    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
    if loop.is_running():
        # If running in an active event loop, run it as a task
        future = asyncio.run_coroutine_threadsafe(
            generate_segment_audio_async(text, voice, output_path), loop
        )
        future.result() # Wait for completion
    else:
        loop.run_until_complete(generate_segment_audio_async(text, voice, output_path))
    return output_path

def generate_voiceovers(segments: list, voice: str = "en-US-GuyNeural") -> list:
    """
    Generates voiceovers for all segments in a script.
    Returns list of segments with 'audio_path' and 'duration' added.
    """
    from moviepy.editor import AudioFileClip
    
    updated_segments = []
    for i, seg in enumerate(segments):
        # Use native Telugu text for speech generation if using a Telugu/Indian voice
        text_to_speak = seg.get("text", "")
        if (voice.startswith("te-IN") or "telugu" in voice.lower()) and "telugu_text" in seg:
            text_to_speak = seg["telugu_text"]
            
        filename = f"segment_{i}.mp3"
        print(f"Generating voiceover for segment {i}: '{text_to_speak[:30]}...' using voice {voice}")
        
        audio_path = generate_segment_audio(text_to_speak, voice, filename)
        
        # Determine duration using MoviePy AudioFileClip
        audio_clip = AudioFileClip(audio_path)
        duration = audio_clip.duration
        audio_clip.close()
        
        seg_copy = seg.copy()
        seg_copy["audio_path"] = audio_path
        seg_copy["duration"] = duration
        updated_segments.append(seg_copy)
        
    return updated_segments

if __name__ == "__main__":
    # Test voice generation
    test_segments = [
        {"text": "Hello, this is a test of the YouTube Automation Agent voice generator."},
        {"text": "It seems to be working perfectly and generating high quality audio."}
    ]
    res = generate_voiceovers(test_segments)
    print("Voiceovers generated:")
    for r in res:
        print(f"- Path: {r['audio_path']}, Duration: {r['duration']}s")
