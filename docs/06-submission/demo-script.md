# Demo video: steps, commands and script

**Goal:** a real screen recording of the working app, **at most 3 minutes** and **at least 500 KB**, saved as `D:\10pearls App challenge\demo\demo.mp4`. Allowed formats are `.mp4`, `.webm` and `.mov`. It earns +5 points.

The guide's required flow: start the app → upload a bill with the image visible → its Level 1 details → answers to a few questions → generate both CSVs for the test bills.

## 1. Before you record (5 minutes)

1. **Protect the submitted CSVs.** The app's Generate button writes to `output/`, and a new run rewords the answers slightly. To keep your submitted files untouched, add this line to `source/.env` for the recording:
   ```
   OUTPUT_DIR=../demo_output
   ```
   Remove the line after recording.
2. **Use only test bills.** They're already in the cache, so they load instantly and use none of your daily Gemini quota. A new bill would use about 1 of your roughly 20 daily reads.
3. **Tidy the screen.** Close other tabs and notifications (turn on Do Not Disturb). Set the browser zoom to 90% so the details fit. Never show `.env` or your API key on screen.
4. **Start the app** in a terminal (PowerShell):
   ```powershell
   cd "D:\10pearls App challenge\source"
   .venv\Scripts\activate
   streamlit run src/bill_decoder/entrypoints/web/app.py
   ```
   The browser opens at <http://localhost:8501>. Leave this terminal visible at the start of the recording; it shows the "start the app" step.
5. **Rehearse once without recording.** Click through the script below so nothing surprises you.

## 2. How to record (Windows 11)

- **Record:** use the **Snipping Tool**. Press `Win + Shift + R`, drag over the whole screen, then click **Start**. Turn the mic on if you'll narrate. Click **Stop** when done; the clip opens and you can **Save as** an `.mp4`.
  - Alternative: the Xbox Game Bar (`Win + Alt + R`). It records a single window, so it won't capture both the terminal and the browser.
- **Trim the wait:** generating the CSVs takes about 3–5 minutes, because it phrases 120 answers. Either:
  - **(A)** record in two clips (stop after clicking Generate, start again when the results show) and join them in **Clipchamp**, which is built into Windows; or
  - **(B)** record one clip and cut the waiting part in Clipchamp (or Photos → Edit → Trim).
- **Export:** 1080p `.mp4`. Check that the file is **≤ 3:00** and **≥ 500 KB**; a real 2-minute 1080p recording is several MB.

## 3. Shot list and narration (about 2:30 in total)

| # | Time | On screen | Say (or show as captions) |
|---|---|---|---|
| 1 | 0:00–0:15 | The terminal with `streamlit run …` and the app opening in the browser | "This is my Utility Bill Decoder for 10Pearls Challenge 001. It reads K-Electric, LESCO and IESCO bills with Gemini and starts with one command." |
| 2 | 0:15–0:35 | The **Upload a bill** tab → click **Browse files** → pick `D:\10pearls App challenge\Challenge - 001\test\bills\KESC_0005.png`. The bill image appears on the left | "I upload a bill. The image is shown, and the app checks the file type and size before using it." |
| 3 | 0:35–1:05 | Right side, **Bill details**: point at the summary amounts, then the dates and readings tables, then the **Charges** and **Taxes** tables. Open **Level 1 JSON** for a second | "These are the Level 1 details: current bill 17,296.50, due date, readings and units, and every charge and tax line. The model only copies printed text; my code turns it into numbers and checks totals, and anything unreadable stays null instead of being guessed." |
| 4 | 1:05–1:40 | **Ask about this bill**: click the suggestion *"How much fuel adjustment am I being charged…"* and wait for the answer. Then type *"Am I consuming more units than in the same month last year?"* and press Enter | "I can ask questions. Every number comes from a tested calculator in code. The model only words the answer, and a guard rejects any number that isn't in the computed facts." |
| 5 | 1:40–1:55 | Switch to the **Use a sample bill** tab → Folder **Test bills** → Bill **IESCO_0002**, a crumpled phone photo. Its details appear | "It also handles tilted, folded phone photos, like this IESCO bill." |
| 6 | 1:55–2:05 | Upload `D:\10pearls App challenge\demo\broken-image.png` in the **Upload a bill** tab. A friendly red error appears | "Bad files get a clear message, not a crash. The same goes for a missing API key or a model outage." |
| 7 | 2:05–2:30 | Sidebar → **Generate level1.csv and level2.csv**. *(Cut the wait.)* The six green validator checks and the two **Download** buttons appear | "Finally, one click runs the same pipeline on all 10 test bills, writes level1.csv and level2.csv, and validates them against the templates." |
| 8 | 2:30–2:40 | Optional: the README on GitHub or in VS Code | "Setup, the models and AI usage are in the README. Thanks!" |

**Tips**
- Move the mouse slowly, and pause about a second on each table.
- If an answer takes a few seconds, keep talking; don't restart.
- If something goes wrong, just re-record. A 2–3 minute take is quick to redo.

## 4. After recording

1. Save the video as `D:\10pearls App challenge\demo\demo.mp4`.
2. Remove `OUTPUT_DIR=../demo_output` from `source/.env`.
3. Rebuild the ZIP, which picks up `demo/demo.mp4` automatically:
   ```powershell
   cd "D:\10pearls App challenge\source"
   .venv\Scripts\python scripts\package.py
   ```
   The output should say `top level: demo, output, source`.
4. Upload `D:\10pearls App challenge\submission\submission.zip` again on the portal; the latest upload counts.

`demo/broken-image.png` is a text file used only for shot 6. The packager includes only `.mp4`, `.webm` and `.mov` files from `demo/`, so it won't go into the ZIP.
