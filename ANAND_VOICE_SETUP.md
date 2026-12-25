# Setting Up the Exact Cloned **"Anand"** Voice

**Sella Voice AI** now includes the **`Anand`** custom voice slot wired for **real** Tamil + English voice cloning—it will **never** silently fall back to a fake/different voice.

Pick **one** of the two real backends below:

---

## Option A (Recommended — Best 24/7 Mobile Quality): **ElevenLabs `Multilingual v2`**

Uses Anand's exact voice, tone, pitch, and pausing across **both Tamil and English** seamlessly, and runs directly inside **Render's free web tier** for 24/7 phone access.

1. **Prep your audio clip** (optional cleanup for best results):
   - Your uploaded recording is **6:39 min** and very clear.
   - Trim out the faint tone/background sound at **`0:03–0:05`** and any long pauses.
   - For an ultra-clean clone, run it once through https://podcast.adobe.com/enhance (free) to remove room echo.
2. **Clone Anand in ElevenLabs**:
   - Sign in at https://elevenlabs.io (Instant/Professional Voice Cloning requires a Starter+ plan).
   - Go to **Voices** → **Add a new voice** → **Instant Voice Cloning** (use the cleanest 1–3 min) or **Professional Voice Cloning** (upload the full ~6:30 min clip for the closest pausing & cadence match).
   - Name the voice **`Anand`**, save it, and copy its **Voice ID**.
   - Go to **Developers / API Keys** and create an API key.
3. **Connect to Sella Voice AI** (never paste keys into GitHub!):
   - **On Render (for mobile phone):**
     Open your `sella-voice-ai` service → **Environment** → add:
     - `ELEVENLABS_API_KEY` = your API key
     - `ANAND_VOICE_ID` = Anand's Voice ID
     - `ELEVENLABS_MODEL_ID` = `eleven_multilingual_v2` *(default)*
     Click **Save, rebuild, and deploy**.
   - **Locally on Windows PowerShell:**
     ```powershell
     $env:ELEVENLABS_API_KEY="your_api_key_here"
     $env:ANAND_VOICE_ID="your_anand_voice_id_here"
     python server.py
     ```
4. Refresh **Sella Voice AI** — **`Anand`** will switch from `SETUP` to **`LIVE`**!

---

## Option B (Free Open-Source GPU): **AI4Bharat `IndicF5` on Google Colab**

Uses AI4Bharat's **`IndicF5`** zero-shot bilingual voice cloning model—specifically built for **Tamil + English**—using a free **T4 GPU** in Google Colab.

1. Open https://colab.research.google.com → **File** → **Upload notebook** → pick [`anand_voice_clone_colab.ipynb`](./anand_voice_clone_colab.ipynb).
2. Switch runtime to **GPU**: **Runtime** → **Change runtime type** → **T4 GPU**.
3. Run the cells in order:
   - Log in with a free Hugging Face token (accept the license on https://huggingface.co/ai4bharat/IndicF5 first).
   - Upload Anand's recording — the notebook automatically extracts and cleans a crisp **12-second reference clip** with its exact pre-filled transcript (`00:18–00:39` mixed Tamil+English, or `00:00–00:12` pure Tamil).
   - The final cell starts a live API server and prints a public `https://...trycloudflare.com` (or ngrok) URL.
4. **Connect that URL to Sella Voice AI**:
   - **On Render:** Set `ANAND_INDICF5_URL` = the printed URL (no trailing slash).
   - **Locally on Windows PowerShell:**
     ```powershell
     $env:ANAND_INDICF5_URL="https://xxxx.trycloudflare.com"
     python server.py
     ```
5. Select **`Anand`** in **Sella Voice AI** and generate any Tamil, English, or mixed passage in his cloned voice!

*(Note: The Colab GPU URL stays active only while the Colab browser tab stays running.)*

---

### Pre-Verified Clean Reference Transcripts from Your Recording

- **Mixed Tamil + English (`00:18–00:25`, best for bilingual cadence)**:
  > `இன்னும் மீதமுள்ள இந்த second fortnight of March வந்து இப்ப நம்ம பயணிச்சு கொண்டிருக்கிறோம். ரொம்ப crucial-ஆன time.`
- **Pure Tamil (`00:00–00:12`)**:
  > `நண்பர்களே அனைவருக்கும் மாலை வணக்கம். நம்ப அணி வந்து ஒரு சிறப்பான வணிகத்தை வந்து இந்த மார்ச் மாதத்துல வந்து இதுவரைக்கும் செய்துட்டு வந்து கொண்டிருக்கிறோம்.`
- **Steady Mixed Pacing (`00:32–00:41`)**:
  > `step by step-ஆ நம்மள கொண்டுட்டு போறது ஒரு அருமையான ஒரு strategy-ஆ அவங்க வகுத்து கொடுத்திருக்காங்க. அத நம்ம முகவர்களும் அருமையா பயன்படுத்தி இருக்கிறோம்.`

> **Consent Reminder:** Only clone a voice that is your own or that you have explicit permission to clone.
