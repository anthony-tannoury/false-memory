"""False memory for words that were never shown (DRM paradigm).

After Roediger & McDermott (1995), J. Exp. Psychol.: Learning, Memory, and
Cognition 21:803-814, Experiment 2. Each list contains 15 words that are all
associates of one word that is NOT in the list (bed, rest, awake... for
"sleep"). The participant studies half of the lists, then takes a recognition
test. Paper result (Table 2): the missing word of a studied list is called
"old" as often as words that were really shown (.72 to .81 against .65 to
.79), and far more often than the words of a non-studied list (.11 to .16).

Run:  python false_memory.py        (add --dev for a windowed test run)
The first screen asks for the language: French, or English (the paper's lists).

The word lists, the texts and the durations are in docs/material.json.
The web page docs/index.html reads the same file and follows the
same steps, so both versions show the same thing.

From the paper: words in the appendix order; the test takes the words at
positions 1, 8 and 10 of every list plus its missing word, for studied and
non-studied lists. The English lists are 12 of
the 24 lists of the paper's appendix, checked word by word against it.

NOT from the paper (check before collecting data):
- THE FRENCH LISTS ARE MY TRANSLATION of the appendix lists. They are not
  published French norms, so the strength of the effect in French is not
  known in advance. Two English lists (rough, sweet) are replaced by two other
  appendix lists (spider, slow) in French, because their translation fails
  ("sucre" would be studied and "sucré" tested; "rough riders" has no
  equivalent). Words that are idioms in English (molehill, haystack) lose
  their link in French.
- The paper played the words on a tape recorder; here they are shown on screen.
- Shorter session (version 2, set in docs/material.json): each person gets 8 of
  the 12 lists, drawn at random (4 studied, 4 not), the first 12 words of each
  list (Experiment 2 used 15; Experiment 1 of the same paper used 12), and
  1.5 s per word as in version 1 (the paper: about 1.5 s). The paper used 24 lists (16 studied) and
  2 min of recall or arithmetic after each list; here no task between lists.
  Version 1 (12 lists of 15 words, 6 studied, 1.5 s) gave 48 test words instead of 32.
- The paper's test also asked for remember / know judgements; here old / new only.
"""
import json
import random
import sys
from pathlib import Path

from expyriment import control, design, misc, stimuli

M = json.loads((Path(__file__).parent / "docs/material.json").read_text("utf-8"))
OLD, NEW = misc.constants.K_f, misc.constants.K_j
LANGUAGE_KEYS = {misc.constants.K_f: "fr", misc.constants.K_e: "en"}


def make_test(lists, studied):
    """Test items: (word, list, kind) for every list, in random order."""
    items = []
    for lure, words in lists.items():
        group = "studied" if lure in studied else "unstudied"
        items += [(words[p - 1], lure, f"{group}_word") for p in M["test_positions"]]
        items.append((lure, lure, f"{group}_lure"))
    random.shuffle(items)
    return items


def results(answers):
    """Values for the end screen, from the test answers (word, list, kind, said_old)."""
    values = {}
    for name, kinds in (("hits", {"studied_word"}), ("lures", {"studied_lure"}),
                        ("fa", {"unstudied_word", "unstudied_lure"})):
        said = [a[3] for a in answers if a[2] in kinds]
        values[name], values["n_" + name] = sum(said), len(said)
        values["p_" + name] = int(100 * sum(said) / len(said) + 0.5)   # same rounding as JS
    words = [a[0] for a in answers if a[2] == "studied_lure" and a[3]]
    values["lure_words"] = f"({', '.join(words)})" if words else ""
    return values


assert results([("bed", "sleep", "studied_word", True), ("rest", "sleep", "studied_word", False),
                ("sleep", "sleep", "studied_lure", True), ("hot", "cold", "unstudied_word", False),
                ("cold", "cold", "unstudied_lure", True)]) == {
    "hits": 1, "n_hits": 2, "p_hits": 50, "lures": 1, "n_lures": 1, "p_lures": 100,
    "fa": 1, "n_fa": 2, "p_fa": 50, "lure_words": "(sleep)"}

for _lang in ("en", "fr"):
    _lists = {lure: words.split() for lure, words in M[_lang]["lists"].items()}
    _words = [w for lure, words in _lists.items() for w in words + [lure]]
    assert len(_lists) == 12 and all(len(words) == 15 for words in _lists.values())
    assert len(_words) == len(set(_words)), "a word appears twice"
    _short = {lure: words[:M["list_length"]] for lure, words in list(_lists.items())[:M["n_lists"]]}
    _test = make_test(_short, set(list(_short)[:M["n_lists"] // 2]))
    assert len(_test) == 4 * M["n_lists"] and sum(k == "studied_lure" for _, _, k in _test) == M["n_lists"] // 2
assert max(M["test_positions"]) <= M["list_length"]

control.set_develop_mode("--dev" in sys.argv)
exp = design.Experiment("false_memory")
control.initialize(exp)
exp.add_data_variable_names(["phase", "word", "list", "kind", "said_old", "rt"])
control.start(skip_ready_screen=True)
# Expyriment sizes text in pixels (20 by default): make it follow the screen height instead.
TEXT_SIZE = max(20, exp.screen.size[1] // 40)
WORD_SIZE = exp.screen.size[1] // 12
stimuli.defaults.textline_text_size = stimuli.defaults.textscreen_text_size = TEXT_SIZE
stimuli.defaults.textscreen_heading_size = round(TEXT_SIZE * 1.3)
blank = stimuli.BlankScreen()


def wait(ms):
    exp.clock.wait(ms, process_control_events=True)    # ESC can quit


stimuli.TextScreen("", M["choose"]).present()
key, _ = exp.keyboard.wait(list(LANGUAGE_KEYS))
language = LANGUAGE_KEYS[key]
exp.data.add_experiment_info(f"language: {language}")
exp.data.add_experiment_info(f"version: {M['version']}")
TEXT = M[language]
chosen = random.sample(list(TEXT["lists"]), M["n_lists"])    # a different set of lists for each person
LISTS = {lure: TEXT["lists"][lure].split()[:M["list_length"]] for lure in chosen}

stimuli.TextScreen(*TEXT["study"]).present()
exp.keyboard.wait()

studied = random.sample(list(LISTS), len(LISTS) // 2)
for number, lure in enumerate(studied, 1):
    stimuli.TextLine(TEXT["list"].format(number, len(studied))).present()
    wait(M["list_pause_ms"])
    for word in LISTS[lure]:
        stimuli.TextLine(word, text_size=WORD_SIZE).present()
        wait(M["word_ms"])
        blank.present()
        wait(M["gap_ms"])
        exp.data.add(["study", word, lure, "studied_word", "", ""])

stimuli.TextScreen(*TEXT["test"]).present()
exp.keyboard.wait()

answers = []
for word, lure, kind in make_test(LISTS, set(studied)):
    blank.present()
    wait(M["test_blank_ms"])
    stimuli.TextLine(word, text_size=WORD_SIZE).present()
    key, rt = exp.keyboard.wait([OLD, NEW])
    exp.data.add(["test", word, lure, kind, key == OLD, rt])
    answers.append((word, lure, kind, key == OLD))
exp.data.save()

stimuli.TextScreen(TEXT["results"][0], TEXT["results"][1].format(**results(answers))).present()
exp.keyboard.wait()

control.end(goodbye_text=TEXT["end"])
