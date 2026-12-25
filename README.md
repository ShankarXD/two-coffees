# Two Coffees
Makes and posts five animated short love stories a day to the Two Coffees Page, on GitHub Actions only.

- `hand.txt` hand-written stories, `stories.txt` new ones from `write.py` (Gemini), from `plan.json`: 1,820 situation and twist pairs, none used twice
- `parse.py` story text to scene list, `voice.py` speech and lip-sync, `score.py` music and sound, `story.js` + `render.mjs` animation and cover, `run.py` posting
- Workflows: **Post reels** (`dry` = a story id makes a test video without posting), **Write stories** (twice a day), **Clock** (20 minute timer), **Key check** (weekly)
- Times and number per day: `config.json`. What was posted: `state.json`

Characters: cast per story by `cast.py` from official VRoid sample models (CC0, or free for commercial use), downloaded at run time from madjin/vrm-samples under their own terms. Voices: Gemini speech (`speech.py`, timing measured with faster-whisper), Kokoro-82M (Apache-2.0) as backup. Rendering: three.js and three-vrm (MIT). Fonts: Poppins (OFL). Stories, score and code are original.
