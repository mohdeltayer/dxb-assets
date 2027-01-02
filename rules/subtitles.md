# Arabic subtitles under an English trailer

NOT IN FORCE. Written on a branch on 2 January 2027 for Mohammad's decision. The switch `subtitles` in
`ops/cadence.json` is off.

When: a Reel keeps the trailer's own sound and people speak English in it.
Not when: a breaking Reel, or a job with `"subtitles": "off"`.

1. Draft: `python3 templates/subtitles.py draft <trailer file> <start> <seconds>`. It listens twice and prints
   `clear` and `UNCLEAR` rows with their times in the file.
2. An UNCLEAR row is left out. It comes back only when a repeat reading or the publisher's own transcript settles it.
   Never guess a word.
3. Check every name against the game's own site. Names stay in Latin letters.
4. Write the Arabic for the meaning, one sentence or clause per row, two rows on screen at most. Run the grammar check.
5. Put the rows in the job: `"subtitles": [[from, to, "Arabic", "English"], ...]`, times in seconds of the trailer file.
6. Keep our news lines few and short. The server moves them into the pauses, so a line and a subtitle are never up
   together. If a line has no pause long enough, the text check names the pauses there are.
7. The final viewer reads the subtitles against the sound like any other text.

If the server has to start the trailer later, only the subtitles of the lost seconds are left out.
