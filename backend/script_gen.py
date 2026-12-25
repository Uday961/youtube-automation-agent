import json
import random
import sys
import google.generativeai as genai
import openai
import anthropic
from backend.config import load_settings

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

FALLBACK_SCRIPTS = {
    "fun_facts": [
        {
            "title": "3 Mind-Blowing Space Facts You Didn't Know! 🌌",
            "description": "Did you know these crazy facts about our universe? Subscribe for more daily facts! #space #facts #science #universe #shorts",
            "tags": ["space", "facts", "science", "universe", "shorts"],
            "segments": [
                {"text": "Did you know that space is completely silent?", "visual_keyword": "galaxy space nebula"},
                {"text": "That's because there is no atmosphere in space for sound waves to travel.", "visual_keyword": "orbit earth stars"},
                {"text": "Also, one day on Venus is longer than one year on Earth!", "visual_keyword": "venus planet space"},
                {"text": "Lastly, there are more trees on Earth than stars in the Milky Way galaxy.", "visual_keyword": "forest trees nature aerial"}
            ]
        },
        {
            "title": "Why is the ocean blue? 🌊",
            "description": "The science behind why our oceans look blue. Subscribe for daily science facts! #ocean #science #facts #nature #shorts",
            "tags": ["ocean", "science", "facts", "nature", "shorts"],
            "segments": [
                {"text": "Have you ever wondered why the ocean looks blue?", "visual_keyword": "ocean waves aerial"},
                {"text": "It is not because it reflects the sky, but because of how water absorbs light.", "visual_keyword": "sunlight underwater ocean"},
                {"text": "Water absorbs red, yellow, and green wavelengths, but lets blue light pass through.", "visual_keyword": "coral reef blue water"},
                {"text": "So, the blue light scatters back to our eyes, making the sea look beautifully blue.", "visual_keyword": "waves beach sunset"}
            ]
        }
    ],
    "stoic_quotes": [
        {
            "title": "How to stay calm under pressure 🧘‍♂️ | Stoic Wisdom",
            "description": "Marcus Aurelius on maintaining inner peace. Subscribe for daily motivation. #stoic #motivation #quotes #philosophy #shorts",
            "tags": ["stoic", "motivation", "quotes", "philosophy", "shorts"],
            "segments": [
                {"text": "You have power over your mind, not outside events.", "visual_keyword": "meditation calm lake sunrise"},
                {"text": "Realize this, and you will find strength.", "visual_keyword": "mountain climber peak sun"},
                {"text": "The happiness of your life depends upon the quality of your thoughts.", "visual_keyword": "forest path sunlight"},
                {"text": "Stay calm, stay focused, and conquer your day.", "visual_keyword": "man standing looking at horizon"}
            ]
        }
    ],
    "tech_news": [
        {
            "title": "The future of AI is here! 🤖",
            "description": "How AI is changing the world today. Subscribe for daily tech updates! #ai #technology #future #tech #shorts",
            "tags": ["ai", "technology", "future", "tech", "shorts"],
            "segments": [
                {"text": "Artificial Intelligence is evolving faster than ever before.", "visual_keyword": "robotics cyber tech network"},
                {"text": "From writing code to generating photorealistic videos in seconds.", "visual_keyword": "computer screen coding graphics"},
                {"text": "It is redefining how we work, play, and communicate.", "visual_keyword": "smart city neon light"},
                {"text": "What do you think the future looks like with AI? Let us know below!", "visual_keyword": "hologram technology hands"}
            ]
        }
    ],
    "history_mysteries": [
        {
            "title": "The Mystery of the Bermuda Triangle 🚢",
            "description": "What is really going on in the Bermuda Triangle? #history #mystery #ocean #shorts",
            "tags": ["history", "mystery", "ocean", "shorts"],
            "segments": [
                {"text": "For decades, ships and planes have vanished in the Bermuda Triangle.", "visual_keyword": "ship ocean storm dark"},
                {"text": "Some blame compass variations, others talk of rogue waves.", "visual_keyword": "stormy sea lightning ocean"},
                {"text": "Yet scientists explain most incidents by simple methane gas explosions.", "visual_keyword": "underwater bubbles sea deep"},
                {"text": "Is it natural, or is there something more? You decide.", "visual_keyword": "radar screen navigation"}
            ]
        }
    ],
    "sports": [
        {
            "title": "3 Insane Sports Records That Will NEVER Be Broken! 🏆",
            "description": "These records are practically set in stone. Subscribe for daily sports stats! #sports #records #facts #football #basketball #shorts",
            "tags": ["sports", "records", "facts", "football", "basketball", "shorts"],
            "segments": [
                {"text": "Some sports records are so crazy, they might never be broken.", "visual_keyword": "stadium stadium lights crowd"},
                {"text": "First, Wilt Chamberlain scoring one hundred points in a single NBA game in 1962.", "visual_keyword": "basketball hoop net court"},
                {"text": "Second, Wayne Gretzky's two thousand eight hundred and fifty-seven career NHL points.", "visual_keyword": "ice hockey player puck"},
                {"text": "Lastly, Cal Ripken Jr. playing in two thousand six hundred and thirty-two consecutive baseball games.", "visual_keyword": "baseball hitter swing stadium"}
            ]
        }
    ],
    "trending": [
        {
            "title": "Why Everyone is Talking About Nuclear Fusion ⚛️",
            "description": "Is this the clean energy source of the future? Subscribe for daily trending tech! #physics #fusion #energy #future #shorts",
            "tags": ["physics", "fusion", "energy", "future", "shorts"],
            "segments": [
                {"text": "Nuclear fusion is currently the hottest topic in science.", "visual_keyword": "nuclear reactor technology science plasma"},
                {"text": "Scientists have achieved net energy gain, recreating the power of the Sun.", "visual_keyword": "sun solar flare cosmos"},
                {"text": "Unlike standard nuclear reactors, fusion produces zero radioactive waste.", "visual_keyword": "clean energy wind turbine solar"},
                {"text": "If commercialized, it could provide limitless clean power for everyone.", "visual_keyword": "modern green city aerial"}
            ]
        }
    ]
}

def generate_script(niche: str, script_mode: str = "auto", manual_script: str = "") -> dict:
    settings = load_settings()
    gemini_key = settings.get("gemini_api_key", "").strip()
    openai_key = settings.get("openai_api_key", "").strip()
    claude_key = settings.get("claude_api_key", "").strip()

    available_models = []
    if gemini_key: available_models.append("gemini")
    if openai_key: available_models.append("openai")
    if claude_key: available_models.append("claude")

    if not available_models:
        print("No API keys found, using fallback script...")
        return get_fallback_script(niche)

    try:
        # Specific sub-instructions based on niche selection
        niche_instructions = ""
        if niche == "psychology_secrets":
            niche_instructions = "Focus on dark psychology tricks, body language hacks, manipulation techniques (and how to defend against them), or subconscious human behavior secrets. Explain the psychological mechanism (HOW it works) and the practical defense or outcome (WHY it matters)."
        elif niche == "unbelievable_realities":
            niche_instructions = "Focus on forbidden historical facts, bizarre secret documents, hidden archaeological discoveries, or unbelievable anomalies that sound fake but are 100% true. You MUST name the specific materials, objects, locations, and explain exactly HOW they were made/found and WHY they exist."
        elif niche == "cosmic_mysteries":
            niche_instructions = "Focus on terrifying cosmic horror, deep space anomalies, bizarre planet environments, or mind-bending universe theories. Provide the exact scientific names (e.g. particular black holes, nebulae) and explain the physics/science behind them (HOW they work, WHY they behave that way)."
        elif niche == "stoic_quotes":
            niche_instructions = "Focus on rare, highly practical stoic stories, deep psychological insights, or lesser-known quotes from philosophers like Marcus Aurelius, Seneca, or Epictetus. Apply them to a specific modern daily struggle and explain HOW to implement it today."
        elif niche == "trending":
            niche_instructions = "Focus on the most viral, talked-about topics RIGHT NOW: AI breakthroughs, shocking world records, viral science discoveries, or events. You must explain the underlying technology, mechanism, or science behind the trend (HOW it works, WHY it is a big deal)."
        elif niche == "satisfaction":
            niche_instructions = "Focus on deeply satisfying, ASMR-style content: incredible craftsmanship, perfect geometry, or engineering precision. Explain the precise physics, materials, and processes used (HOW they achieve perfection, WHY it looks so clean)."
        else:
            niche_instructions = f"Focus on bizarre, highly surprising, and lesser-known details about the niche '{niche}'. Explain the exact causes, names, and reasons (HOW and WHY) behind them."

        # Fetch recent titles from history to avoid duplicates
        from backend.config import DATA_DIR
        import os
        history_file = os.path.join(str(DATA_DIR), "history.json")
        recent_titles = []
        if os.path.exists(history_file):
            try:
                with open(history_file, "r", encoding="utf-8") as f:
                    history = json.load(f)
                    # Get the titles of the last 5 videos in this niche
                    recent_titles = [item.get("title", "") for item in history if item.get("niche") == niche][-5:]
            except Exception:
                pass

        avoid_instruction = ""
        if recent_titles:
            avoid_instruction = f"Do NOT write a script about any of these topics/titles: {json.dumps(recent_titles)}. Choose a completely different topic."

        # Add a random seed to prompt to force generation of a different topic
        seed_value = random.randint(1000, 9999)
        
        target_duration = int(settings.get("video_duration", 45))
        content_language = settings.get("content_language", "english")
        is_telugu = content_language == "telugu"
        language_instruction = ""
        if is_telugu:
            language_instruction = """
             LANGUAGE MODE: ROMANIZED TELUGU (Tenglish)
             Write ALL segment 'text' fields in ROMANIZED Telugu — that means Telugu words and
             meaning, but spelled out in ENGLISH ALPHABET (Roman script), NOT in Telugu Unicode script.
             This is called "Tenglish" and is extremely popular on Telugu YouTube.

             RULES for Romanized Telugu text:
             - Write exactly how a Telugu person would PRONOUNCE it using English letters.
             - Example: Instead of "నీకు ఆది తెలుసా?", write: "Neeku adi telusaa?"
             - Example: Instead of "ఇది నిజంగా shocking!", write: "Idi nijamga shocking!"
             - Mix Telugu words with common English words naturally (how Telugu people actually speak).
             - Subtitles must be 100% readable using English letters only. No Telugu Unicode characters.
             - DO NOT use any Telugu Unicode script characters (తెలుగు) anywhere in segment text.

             The outro MUST be: "Chusinduku dhanyavadalu, mronni videos kosam subscribe cheyyandi."

             CONTENT: Cover the niche topic but narrate it as if speaking casually to a Telugu friend.
             Keep the energy high, surprising facts, and punchy sentences in Tenglish style.
            """
        # Generate script for (target - 5)s to leave a 5-second buffer
        script_target = max(20, target_duration - 5)
        # Visual Pacing: Target 4.5s average clip duration (instead of 7-8s) to maximize audience retention
        target_segments = max(6, round(script_target / 4.5))
        # Speech speed: ~2.5 words/sec for natural TTS speech
        max_words_per_segment = round(4.5 * 2.5)  # 11 words max per segment
        max_total_words = round(script_target * 2.5)  # total word budget for entire script

        if script_mode == "manual" and manual_script.strip():
            prompt = f"""
            You are an expert YouTube content creator. The user has provided an exact script for a YouTube video.
            Your task is to format this script exactly as written into our required JSON structure, generating appropriate visual keywords.
            
            User's Script:
            {manual_script}
            
            Output MUST be valid JSON (do not include markdown code block syntax) with the following structure:
            {{
                "title": "A catchy title based on the script",
                "description": "Engaging description with relevant hashtags",
                "tags": ["tag1", "tag2", "tag3", "tag4", "tag5"],
                "segments": [
                    {{
                        "text": "Exact text chunk from the script to be spoken in this segment",
                        "visual_keyword": "3-4 keywords of high-quality stock footage to search on Pexels for this segment"
                    }}
                ]
            }}
            """
        # Check if an active trained style blueprint is set
        active_style_id = settings.get("active_style_id", "")
        style_instruction = ""
        if active_style_id:
            try:
                from backend.style_analyzer import load_styles
                styles = load_styles()
                if active_style_id in styles:
                    bp = styles[active_style_id]
                    style_instruction = f"""
                     === TRAINED VIRAL STYLE BLUEPRINT: '{bp.get('name')}' ===
                     You MUST condition the script on this learned viral formula:
                     - Hook Formula: {bp.get('hook_formula')}
                     - Storytelling Arc: {bp.get('storytelling_arc')}
                     - Tone & Delivery: {bp.get('tone')}
                     - Visual Search Keywords Style: {bp.get('visual_style_prompt')}
                     - Sentence Pacing & Structure: {bp.get('sentence_structure')}
                    """
            except Exception as bp_err:
                print(f"Error loading style profile: {bp_err}")

        prompt = f"""
            You are a world-class YouTube Shorts scriptwriter AND SEO expert who understands exactly how the YouTube algorithm works in 2025.
            Your scripts achieve 90%+ audience retention because they use proven psychological hooks and viral structures.
            Your metadata (titles, tags, descriptions) are engineered to maximize CTR, impressions, and discoverability.
            Generate a completely unique, mind-blowing script for a YouTube Short.

            Niche focus: {niche}.
            Specific focus instructions: {niche_instructions}
            {style_instruction}
            {language_instruction}
            {avoid_instruction}
            Random seed (for uniqueness): {seed_value}

             === YOUTUBE ALGORITHM RULES (FOLLOW STRICTLY) ===

             RULE 0 — ULTRA-SIMPLE & ACCESSIBLE LANGUAGE (10-YEAR-OLD LEVEL):
             Every sentence MUST use simple, clear, everyday words that anyone — even a 10-year-old child — can easily understand.
             - Absolutely NO complex medical, scientific, or academic jargon (e.g. instead of "meticulous excision", say "carefully cut out"; instead of "parasitic twin", say "a twin that didn't grow"; instead of "sinus chambers", say "air spaces inside the head").
             - Keep words short, natural, and conversational.
             - If you must mention a hard scientific concept, explain it instantly in 3 simple words.

             RULE 1 — OUTRO CALL TO ACTION (LAST SEGMENT):
             The final segment MUST end exactly with: "Thank you for watching, and subscribe for more."
             (If Telugu mode, use: "చూసినందుకు ధన్యవాదాలు, మరిన్ని వీడియోల కోసం సబ్స్క్రైబ్ చేయండి.")

             RULE 2 — OPEN LOOP HOOK (Segment 1):
             Start with a SHOCKING, COUNTER-INTUITIVE, or CONTROVERSIAL opening. The viewer must feel they CANNOT scroll away.
             Examples of powerful hooks:
             - "Scientists just confirmed what they tried to hide for 50 years..."
             - "The richest man in history was NOT Elon Musk, and the number will shock you."
             - "Your brain is literally lying to you right now."
             NEVER start with "Hey guys", "Did you know", or generic greetings.

             RULE 3 — PATTERN INTERRUPTS (Every 2nd segment):
             Every even-numbered segment must introduce a shocking twist or pivot.
             Use: "But it gets weirder...", "Almost nobody knows this...", "That's when they found...", "Here's what they don't tell you..."

             RULE 4 — HIGH DATA DENSITY & CLARITY (PREVENT VAGUENESS):
             Every sentence must contain a specific fact, number, name, or statistic.
             Avoid vague statements at all costs. You MUST explain the "HOW" and "WHY" of the facts.
             For example: If you mention a "flat surface that bends light", you MUST explain *what* the surface is (e.g., "a sphere made of pure silicon-28 atoms") and *why* it is flat (e.g., "to define the exact mass of a kilogram"). Never leave a concept unexplained or sounding like generic clickbait.

             RULE 5 — ENGAGEMENT BAIT (2nd to last segment):
             Add a "Comment below if..." or "Did you know this?" question to drive comments (major ranking signal).

             RULE 6 — CONCRETE VISUAL KEYWORDS:
             The "visual_keyword" field MUST be highly concrete, specific, and describe physical objects, actions, or locations.
             Avoid abstract words. For example: Use "spinning galaxy nebula space animation" instead of "space mystery"; use "futuristic lab silicon wafer microscope" instead of "scientific advancement". This ensures Pexels returns high-quality, relevant footage.

             === SEO & METADATA RULES ===

             TITLE FORMULA (pick best fit):
             - "[Shocking number/word] [Topic] That Will [Emotional Outcome] 😱"
             - "The [Superlative] [Topic] Nobody Talks About [Emoji]"
             - "Why [Common Belief] Is COMPLETELY WRONG [Emoji]"
             Max 60 characters. Must include 1-2 emojis. Must create curiosity gap.

             DESCRIPTION FORMULA (critical for SEO):
             - Line 1: Powerful hook sentence that MIRRORS the video hook (so YouTube indexes it for search).
             - Line 2: Clear CTA: "Follow for more daily [niche topic] facts that will blow your mind!" or "Follow for daily mind-bending videos!" (Ensure correct, natural English grammar!).
             - Line 3+: 3-5 keyword-rich sentences expanding on the topic (helps SEO ranking).
             - End with 5-8 HASHTAGS: Mix of high-volume (#shorts #viral #facts) + niche-specific (#psychology #space #stoicism).
             - Include relevant keywords in the description body (not just hashtags).

             TAGS FORMULA (20 tags for maximum reach):
             Mix these categories:
             1. High-volume broad tags: "shorts", "viral", "facts", "mindblowing", "interesting"
             2. Niche-specific tags: related to the exact topic of this video
             3. Long-tail tags: 2-3 word combinations that people search (e.g., "psychology tricks", "space facts", "stoic wisdom")
             4. Trending tags for the niche: pick current viral tags in this category
             Generate EXACTLY 20 unique tags.

             === SCRIPT STRUCTURE ===
             Segment 1: OPEN LOOP HOOK (shocking, irresistible)
             Segments 2 to {target_segments - 2}: CONTENT (with pattern interrupts on even segments)
             Segment {target_segments - 1}: ENGAGEMENT QUESTION ("Comment if you knew this!" or similar)
             Segment {target_segments}: CONCLUSION (ends exactly with required outro)

             Output MUST be valid JSON (no markdown code blocks) with this structure:
             {{
                 "title": "Viral YouTube Short title with 1-2 emojis (max 60 chars, uses TITLE FORMULA above)",
                 "description": "Full SEO-optimized description following DESCRIPTION FORMULA. Must be 80-120 words. End with hashtags.",
                 "tags": ["tag1", "tag2", ... exactly 20 tags total],
                 "segments": [
                     {{
                         "text": "Spoken text for this segment (in English, or in Romanized Telugu/Tenglish if in Telugu mode). STRICT LIMIT: max {max_words_per_segment} words.",
                         "telugu_text": "Corresponding native Telugu Unicode script version of this segment text. (Example: 'నీ కళ్ళు నీకు తెలియకుండానే...'). (Only generate this field if Telugu mode is active, otherwise omit it). STRICT LIMIT: max {max_words_per_segment} words.",
                         "visual_keyword": "3-4 specific Pexels search keywords matching the visual content"
                     }}
                 ]
             }}

             ⚠️ CRITICAL RULES — VIOLATING THESE BREAKS THE VIDEO:
             1. Generate EXACTLY {target_segments} segments.
             2. ⏱️ EACH segment: MAX {max_words_per_segment} WORDS. Count carefully.
             3. ⏱️ TOTAL words across ALL segments: MAX {max_total_words} WORDS.
             4. No brackets, hashtags, asterisks, or special symbols INSIDE segment 'text' fields.
             5. Short punchy sentences — 1-2 sentences per segment ONLY.
             6. Tags must be lowercase, single or two-word strings (no hashtag symbol in the tags array).
             """

        model_choice = random.choice(available_models)
        print(f"Using {model_choice} for script generation...")
        
        if model_choice == "gemini":
            genai.configure(api_key=gemini_key)
            models_to_try = []
            try:
                available_list = [m.name for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]
                flash_models = [m for m in available_list if 'flash' in m.lower() and not any(x in m.lower() for x in ['tts', 'audio', 'embedding', 'bidi', 'vision'])]
                pro_models = [m for m in available_list if ('pro' in m.lower() or 'experimental' in m.lower()) and not any(x in m.lower() for x in ['tts', 'audio', 'embedding', 'bidi', 'vision'])]
                models_to_try = flash_models + pro_models
            except Exception as list_err:
                print(f"Error listing Gemini models: {list_err}. Using hardcoded fallbacks.")
            
            if not models_to_try:
                models_to_try = ['gemini-2.5-flash']
            
            last_err = None
            response = None
            for model_name in models_to_try:
                print(f"Attempting script generation with model: {model_name}")
                try:
                    model = genai.GenerativeModel(model_name)
                    response = model.generate_content(
                        prompt,
                        generation_config={"response_mime_type": "application/json"},
                        request_options={"timeout": 45.0}
                    )
                    break
                except Exception as model_err:
                    print(f"Model {clean_model_name} failed: {model_err}")
                    last_err = model_err
                    
            if response is None:
                raise last_err or Exception("All Gemini models failed to generate content.")
                
            script_data = json.loads(response.text)
        elif model_choice == "openai":
            client = openai.OpenAI(api_key=openai_key)
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                response_format={ "type": "json_object" }
            )
            script_data = json.loads(response.choices[0].message.content)
        elif model_choice == "claude":
            client = anthropic.Anthropic(api_key=claude_key)
            response = client.messages.create(
                model="claude-3-5-haiku-latest",
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}]
            )
            text_content = response.content[0].text
            if "```json" in text_content:
                text_content = text_content.split("```json")[1].split("```")[0]
            elif "```" in text_content:
                text_content = text_content.split("```")[1].split("```")[0]
            script_data = json.loads(text_content.strip())
        # Post-generation enforcement: truncate segments that exceed word limit and append required CTA
        segments = script_data.get("segments", [])
        if segments:
            for idx, seg in enumerate(segments):
                words = seg.get("text", "").split()
                if len(words) > max_words_per_segment:
                    truncated = " ".join(words[:max_words_per_segment])
                    if not truncated.endswith((".", "!", "?")):
                        truncated = truncated.rstrip(",;:") + "."
                    seg["text"] = truncated
            
            # Enforce required CTA at the end of the last segment
            import re
            last_seg = segments[-1]
            last_text = last_seg.get("text", "").strip()
            # Pick correct outro based on language
            content_language = settings.get("content_language", "english")
            if content_language == "telugu":
                # Romanized Telugu outro
                outro = "Chusinduku dhanyavadalu, mronni videos kosam subscribe cheyyandi."
                outro_check = "chusinduku"  # Unique word from Romanized Telugu outro
                
                # Native Telugu Unicode outro
                telugu_outro = "చూసినందుకు ధన్యవాదాలు, మరిన్ని వీడియోల కోసం సబ్స్క్రైబ్ చేయండి."
                
                # Check and append for telugu_text if present in the segment
                last_telugu_text = last_seg.get("telugu_text", "").strip()
                if last_telugu_text and "ధన్యవాదాలు" not in last_telugu_text and "సబ్స్క్రైబ్" not in last_telugu_text:
                    if not last_telugu_text.endswith((".", "!", "?", "।")):
                        last_telugu_text = last_telugu_text.rstrip(",;:|") + "."
                    last_seg["telugu_text"] = f"{last_telugu_text} {telugu_outro}".strip()
            else:
                outro = "Thank you for watching, and subscribe for more."
                outro_check = "thank you for watching"

            clean_last = last_text.lower()
            if outro_check not in clean_last:
                # Append the correct outro with proper punctuation
                if last_text and not last_text.endswith((".", "!", "?")):
                    last_text = last_text.rstrip(",;:") + "."
                last_seg["text"] = f"{last_text} {outro}".strip()

            script_data["segments"] = segments

        return script_data

    except Exception as e:
        print(f"Error calling APIs: {e}. Falling back...")
        return get_fallback_script(niche)

def get_fallback_script(niche: str) -> dict:
    from backend.config import DATA_DIR
    import os
    
    # Load fallback scripts from fallback_scripts.json
    scripts_dict = FALLBACK_SCRIPTS
    fallback_json_path = os.path.join(os.path.dirname(__file__), "fallback_scripts.json")
    if os.path.exists(fallback_json_path):
        try:
            with open(fallback_json_path, "r", encoding="utf-8") as f:
                scripts_dict = json.load(f)
        except Exception as e:
            print(f"Failed to load fallback_scripts.json: {e}")

    scripts_list = scripts_dict.get(niche, scripts_dict.get("fun_facts", []))
    if not scripts_list:
        return FALLBACK_SCRIPTS["fun_facts"][0]

    # Find the recently used script titles from history to avoid repeating them
    history_file = os.path.join(str(DATA_DIR), "history.json")
    recent_titles = []
    if os.path.exists(history_file):
        try:
            with open(history_file, "r", encoding="utf-8") as f:
                history = json.load(f)
                # Find last 4 titles for this niche
                recent_titles = [item.get("title", "") for item in history if item.get("niche") == niche][-4:]
        except Exception:
            pass

    # Filter out recent titles if we have other choices
    available_scripts = [s for s in scripts_list if s.get("title") not in recent_titles]
    
    # If all options are filtered out (which shouldn't happen with 8 options),
    # fallback to just excluding the very last one
    if not available_scripts and len(recent_titles) > 0:
        available_scripts = [s for s in scripts_list if s.get("title") != recent_titles[-1]]

    # If still empty, use all scripts
    if not available_scripts:
        available_scripts = scripts_list

    chosen = random.choice(available_scripts)
    return chosen

if __name__ == "__main__":
    # Test script generator
    print(json.dumps(generate_script("fun_facts"), indent=2))
