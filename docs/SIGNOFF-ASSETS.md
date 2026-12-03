# Sign-off assets: the standard

A **sign-off asset** is anything a human has to look at in order to make a
decision: a `VERIFY` card on the review hub, its evidence images, the panel
beside it, and the question an agent asks at the end of the walk.

The point is not to record what the agent knows. The point is to let a person who
was not in the loop decide correctly, in a minute or two.

This standard exists because on 2026-12-02 a reviewer looked at four eye-law
evidence sheets and answered honestly: "are the circles supposed to be showing
where the eyes are supposed to be? I don't understand what I'm being told here."
The measurements behind that card were sound. The assets were not. Every rule
below traces to a fault that was actually shipped and then caught.

## 1. The bar, in numbers

Score the card text with `~/dev/prose-scanners/scripts/readability_metrics.py`.
Do not eyeball it.

| Metric | Bar |
|---|---|
| Flesch-Kincaid grade | at most 10 |
| Flesch reading ease | at least 55 |
| Average sentence length | at most 20 words |
| Longest sentence | at most 35 words |
| Banned-phrase violations | 0 hard |

The card prose that morning measured grade 23.0, ease 26.3, 54.1 words per
sentence, longest 200. That is post-graduate technical prose, addressed to a busy
person deciding whether to repaint four fish.

## 2. Every asset goes through an unslop pass

The skill is **unslop** from `poteto/noodle`, installed globally at
`~/.config/opencode/skill/unslop` (symlinked from `~/dev/noodle`). It is a
checklist of 25 AI writing patterns plus a "add soul" section. Work through it:
scan for the patterns, rewrite preserving meaning and tone, then ask "what makes
this obviously AI generated" and fix what is left.

The rules that bite hardest on engineering prose:

- Rule 13, no em dashes. They are an AI tell. Use a period, a comma, or brackets.
- Rule 16, no inline-header lists like "**Performance:** Performance improved". Write prose.
- Rule 19, straight quotes, not curly.
- Rule 11, pick one word for one thing and repeat it. Do not cycle synonyms to look varied.
- Rule 17, sentence-case headings.
- "Vary rhythm": short sentences, then longer ones that take their time. A run of
  same-length sentences reads as machine output, which is what tripped the
  cadence tell here.

The `prose-scanners` repo (`~/dev/prose-scanners`, the other project called
"unslop") is not the skill. It is the instrument, and it is what makes the bar in
§1 enforceable:

```bash
python3 ~/dev/prose-scanners/scripts/readability_metrics.py CARD.txt
python3 ~/dev/prose-scanners/scripts/banned_phrase_scan.py CARD.txt
python3 ~/dev/prose-scanners/scripts/structure_scan.py --genre docs CARD.txt
python3 ~/dev/prose-scanners/scripts/validate_preservation.py OLD.txt NEW.txt
```

Then apply the part no scanner can: the jargon test. Circle every noun the reader
was never given a definition for. In the eye lane that was "anchor", "annulus",
"arc", "law" and "fidelity-gated replay". Five words, and they were the argument.

## 3. Plain language, specifically

- Say what the thing is before you say what it did. "The red circle is the spot the
  checker measured" comes before any number.
- One idea per sentence. No sentence with two semicolons.
- Name the actor. "The checker looked at a fin ray," not "the anchor was selected."
- Give a number a comparison. Not "arc 0.09" but "arc 0.09 against a floor of
  0.35, so it needed four times what it found."
- Put the conclusion in the first line. A card title is a sentence: "The checker
  is wrong, not the fish."
- If a reader cannot answer "so what do I pick?" from the first screen, the asset
  is not finished.
- **Reading ease is not understanding.** A walk question scored grade 6.3 with ease 79,
  comfortably inside the bar, and the reviewer still answered "I have no idea what most
  of these choices are". Sentence weight was never the whole problem; undefined nouns
  were. So every domain word a card leans on has to be glossed on the same screen, in a
  `WHAT THE WORDS MEAN` block, one `term = plain words` per line. `review_page.py
  --check` enforces it (`JARGON`, `undefined_jargon()`) and fails an open card that uses
  a listed term without a gloss. When you add jargon to a card, add it to the list.
- Write the glossary terms capitalised, or the readability scanner will not see them as
  sentences. It breaks a sentence only at a period followed by a **capital**, so a line
  like `arc = … 0.35.` followed by `cleared = …` measures as one 36-word sentence and
  fails the max-length bar for a reason that is real but not the one you were chasing.
- The same splitter makes ALL-CAPS section heads swallow the next sentence. End a head
  with a period, or keep the sentence after it short enough that the merged run still fits.

## 4. Evidence images

`review_page.py --check` rejects a card with no image. That is a floor, not a ceiling.

- Typeset the measurement; never illustrate it. `pilot/evidence_panel.py` renders
  label/value rows and bars from a rows file, so every character traces to a script.
- Read numbers from the published artifact (JSON or the digest text), never
  retyped, so the image cannot drift from the evidence.
- Use the instrument's own published overlay when one exists. Redrawing the same
  measurement by hand produced two wrong exhibits before `evidence_png` was reused.
- Use the citable instrument for a quoted number. An ad-hoc annulus here gave 48%
  where the published `bg_in_ring` gives 53%; the difference is the definition, and
  the published one is the one a verdict rests on.
- Every panel names its tree and date in the footer, and the card links the
  literal log file beside it.

## 5. Look at the render, and let a checker disagree with you

An exit code proves the script ran. It does not prove the image is legible or the
text is intact. Every fault below was invisible until something looked:

| Fault | What it produced | The rule |
|---|---|---|
| `fonts()` ended in `while True: yield` | `list(fonts())` grew until the OOM killer fired | Never materialise a generator you did not bound. |
| Bar rows unpacked one column off | 3.39 MB rendered as a label, every bar at 0% | After building a chart, look at the chart. |
| Circles drawn from raw `pos`, scaled twice | Markers off the fish, into the header | Take coordinates from the renderer that published them. |
| Colour sampled at the marker's own pixels | A check that always passed while the marker was wrong | Assert position, not presence. A check that samples its own drawing is not a check. |
| Captions placed before measuring the text | Rows collided, verdicts overwrote titles | Lay out, measure, then draw. |
| Canvas narrower than the pasted image | The close-up ran off the right edge | Assert the composite fits. |
| Implicit string concatenation without the wrap space | "`arc`" + "`0.335`" rendered as `arc0.335`, gluing words at 88 chars | Diff the rendered text, not the source. `validate_preservation.py` caught this one by reporting the glued tokens as lost facts. |
| A font path that does not exist on this host, silently falling back | `load_default()` answers a size-15 request with size 10 and a 2 px space: `0.094of0.35`, `bothrules`, at exit code 0 | Resolve fonts in one place (`pilot/panel_font.py`); assert the returned **size** and the space width; raise, never fall back. |
| Layout measured a value column, the draw site kept the old hard-coded 230 px | Values printed straight through long labels (`fish failing, shipped rule3`) | Check the rendered **ink** in the gap (`find_overprint`), and give that checker a fake to catch. |

Re-check after any change to geometry, font or wording, because each moves the layout.

## 6. Robustness per item

A card is not done until it has all four:

1. A visual the reader can interpret without help (rules 4 and 5).
2. A `HOW TO CHECK` line with the literal command, copied, not paraphrased.
3. The agent has actually run that command this session and pasted its real
   output, including where it refutes the agent.
4. Measured numbers only (repo law of 2026-11-29): nothing quoted off an overlay by eye.

## 7. The gate

`tools/review_page.py --check` audits every open item's prose against §1 and fails
a card that reads above the bar. Cadence tells are blocking; word repetition is
advisory, because unslop rule 11 says to repeat one term deliberately, and "eye",
"checker" and "law" have no better synonyms. If the scanners are missing the check
reports `N/A` and fails, because an unenforced bar is not a met one.

Run it after every card edit, and prove the result on the served page.
