# Two Coffees
Makes and posts five animated short love stories a day to the Two Coffees Page, on GitHub Actions only.

- `hand.txt` hand-written stories, `stories.txt` new ones from `write.py` (Gemini), from `plan.json`: 1,820 situation and twist pairs, none used twice
- `parse.py` story text to scene list, `voice.py` speech and lip-sync, `score.py` music and sound, `story.js` + `render.mjs` animation and cover, `run.py` posting
- Workflows: **Post reels** (`dry` = a story id makes a test video without posting), **Write stories** (twice a day), **Clock** (20 minute timer), **Key check** (weekly)
- Times and number per day: `config.json`. What was posted: `state.json`

Characters: cast per story by `cast.py` from official VRoid sample models (CC0, or free for commercial use), downloaded at run time from madjin/vrm-samples under their own terms. Voices: Gemini speech (`speech.py`, timing measured with faster-whisper), Kokoro-82M (Apache-2.0) as backup. Rendering: three.js and three-vrm (MIT). Fonts: Poppins (OFL). Stories, score and code are original.

## Little Town (narrated 3D stories, many characters)
- `town.txt`, `town_more.txt`, `bank/*.txt`, `town_bank.txt` stories in two parts (ids `t...a`, `t...b`); every ` / ` in the text is a cut and has one `>` shot line
- `tvoice.py` narrator voice and word times, `tscore.py` music and sound, `town.js` + `town/` the 3D world, people and cameras, `package.py ID` the full production package
- `run.py` takes these stories first in every slot, Part 2 always right after Part 1. Post one now: workflow **Post reels**, field `now`

### My Instagram: stories for grown-ups (since 1 Jan 2027)
`night.txt` holds the hand-written model stories, `night_bank.txt` the ones the writer adds, `night_concepts.txt` the ideas. Every story has a `mood:` (love, revenge, mystery, sad, funny, drama). `insta.py` lets the moods take turns, and `power()` gives a mood more turns when its reels did better than average. `usa_write.py` writes the mood that runs short first and learns from the numbers every day. Adults only, tension instead of anything explicit, no drug or drink made attractive: Instagram does not recommend such posts to people who do not follow.
