"""Readers of the winner files for docs/STUDIES.md (AG8): one function per shape of winner file. Each reads what a contest decided and returns three sentences, the result, the
outcome (what was chosen or kept) and the reason (the rule that was applied), built only from fields of the file. Every number goes through a `Recorder`, which formats it and
remembers the file and pointer it was read from (docs/STUDIES.keys.csv), so a number of STUDIES.md can be checked against the file it came from; a number inside a rule text is
recorded token by token. Pointers are the dotted pointers of ew.report.files (`numbers.mean_metric`, `groups.ledger.gain`, `decisions[1].gain`), `len:<pointer>` is the size of a
list or a dict and `token<i>:<pointer>` the i-th number written in a text. The reader to use for a contest is named in configs/studies.yaml. Nothing here reads or writes a file.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple

from ew.report import aggregate as AG
from ew.report import files as FL
from ew.report.cell import REPORT_DECIMALS, format_number

NUMBER_TOKEN = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?:e-?\d+)?", re.I)       # a number written as a word of its own (not the 39 of W39); a leading minus is a sign
KEY_COLUMNS = ["study", "field", "label", "text", "source", "pointer"]


@dataclass
class Parts:
    """What a reader says about one winner file."""
    result: str
    outcome: str
    reason: str


def yes_no(flag: Any) -> str:
    return "yes" if flag else "no"


def list_text(items: List[str], empty: str = "none") -> str:
    return ", ".join(items) if items else empty


def plural(n: int, one: str, many: str) -> str:
    """`one` for a count of one, `many` for any other count."""
    return one if n == 1 else many


class Recorder:
    """Formats the numbers of one document source and remembers where each came from: rows of (study, field, label, text, source, pointer)."""

    def __init__(self, study: str, source: str, body: Any, metric: str = "", rule_words: Optional[Dict[str, str]] = None):
        self.study, self.source, self.body, self.metric = study, source, body, metric
        self.rule_words = rule_words or {}
        self.field = "result"
        self.rows: List[Tuple[str, str, str, str, str, str]] = []

    def _note(self, label: str, text: str, pointer: str) -> None:
        self.rows.append((self.study, self.field, label, text, self.source, pointer))

    def value(self, pointer: str) -> Any:
        return FL.pointer_value(self.body, pointer)

    def num(self, pointer: str, label: str, decimals: Optional[int] = None) -> str:
        """A number of the file as table text (a whole number as it is, any other with the report's decimals; a very small one in scientific form); `n/a` for a null."""
        v = self.value(pointer)
        if v is None:
            return "n/a"
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise TypeError(f"{pointer} is not a number")
        text = format_number(v, REPORT_DECIMALS if decimals is None else decimals)
        self._note(label, text, pointer)
        return text

    def size(self, pointer: str, label: str) -> str:
        """The number of entries of a list or a dict of the file."""
        n = len(self.value(pointer))
        self._note(label, str(n), f"len:{pointer}")
        return str(n)

    def derived(self, label: str, value: int, how: str) -> str:
        """A count worked out from the source (the entries of a contest YAML); `how` names the function the check repeats."""
        self._note(label, str(value), how)
        return str(value)

    def verbatim(self, pointer: str, label: str) -> str:
        """A text of the file as it is; every number written in it is recorded."""
        s = str(self.value(pointer))
        for i, token in enumerate(NUMBER_TOKEN.findall(s)):
            self._note(f"{label} (number {i + 1} of the text)", token, f"token{i}:{pointer}")
        return s

    def setting(self, pointer: str, label: str) -> str:
        """A setting (a dict of the file) as `key=value` text; every number in it, also inside a list, is recorded as it is written."""
        value = self.value(pointer)
        for key, v in sorted(value.items()):
            self._setting_numbers(f"{pointer}.{key}", v, f"{label}: {key}")
        return AG.setting_text(value)

    def _setting_numbers(self, pointer: str, v: Any, label: str) -> None:
        if isinstance(v, bool) or v is None:
            return
        if isinstance(v, (int, float)):
            self._note(label, str(v), pointer)
        elif isinstance(v, (list, tuple)):
            for i, x in enumerate(v):
                self._setting_numbers(f"{pointer}[{i}]", x, f"{label} [{i}]")

    def rule_sentence(self, pointer: str = "rule") -> str:
        """The rule of a selector in words, then the rule text of the file as it is (a rule given as a dict of thresholds is written out)."""
        rule = self.value(pointer)
        if isinstance(rule, dict):
            return (f"the add-on or switching rule: a gain of at least {self.num(pointer + '.min_gain', 'minimum gain')} and better in at least "
                    f"{self.num(pointer + '.folds_better', 'folds that must be better')} folds")
        text = self.verbatim(pointer, "rule")
        words = self.rule_words.get(text.split(" (")[0].strip())
        return f"{words}: {text}" if words else text


def _winner_line(rec: Recorder, prefix: str, entry: Dict[str, Any], label: str) -> str:
    return (f"{entry.get('candidate', 'index setting')}, setting {rec.setting(prefix + '.setting', label + ': setting')}, mean {rec.metric} {rec.num(prefix + '.mean_metric', label)} over "
            f"{rec.size(prefix + '.fold_scores', label + ': folds')} fold(s)")


# ------------------------------------------------------------------------------------------------ one reader per shape of winner file
def selector(rec: Recorder, b: Dict[str, Any]) -> Parts:
    """The shape of the generic selector: setting, numbers, runner_up, tie_flag, rule (predictor, calibration, duplicates, extras, issue_type, label_classifier)."""
    s, ru = b["setting"], b.get("runner_up")
    rec.field = "result"
    result = (f"winner {s['candidate']} ({s['family']}), setting {rec.setting('setting.params', 'winner setting')}, mean {rec.metric} {rec.num('numbers.mean_metric', 'winner mean')} over "
              f"{rec.size('numbers.fold_scores', 'folds')} fold(s)")
    if ru:
        result += f"; runner-up {ru['candidate']} {rec.num('runner_up.mean_metric', 'runner-up mean')}"
    result += f"; tie flag: {yes_no(b.get('tie_flag'))}"
    rec.field = "decision"
    outcome = f"{s['candidate']} is chosen" + (" (the reference setting)" if s.get("reference") else "")
    rec.field = "reason"
    return Parts(result, outcome, rec.rule_sentence("rule"))


def detector(rec: Recorder, b: Dict[str, Any]) -> Parts:
    """The shape of the detector contests: winner, runner_up, top1, top3, rule, tie_flag."""
    w, ru = b["winner"], b.get("runner_up")
    rec.field = "result"
    result = "winner " + _winner_line(rec, "winner", w, "winner mean")
    if ru:
        result += f"; runner-up {ru['candidate']} {rec.num('runner_up.mean_metric', 'runner-up mean')}"
    if b.get("top3"):
        result += "; best three: " + list_text([x["candidate"] for x in b["top3"]])
    result += f"; tie flag: {yes_no(b.get('tie_flag'))}"
    rec.field = "decision"
    outcome = f"{w['candidate']} is the best detector" + (" (a reference)" if w.get("reference") else "")
    rec.field = "reason"
    return Parts(result, outcome, rec.rule_sentence("rule"))


def fix(rec: Recorder, b: Dict[str, Any]) -> Parts:
    """The shape of the fix classifier: winner with its top-3 accuracy, the floor and the rule."""
    w, ru = b["winner"], b.get("runner_up")
    rec.field = "result"
    result = ("winner " + _winner_line(rec, "winner", w, "winner mean") + f"; mean top-three accuracy {rec.num('winner.mean_top3', 'winner top-three accuracy')} "
              f"(floor {rec.num('top3_floor', 'top-three floor')})")
    if ru:
        result += f"; runner-up {ru['candidate']} {rec.num('runner_up.mean_metric', 'runner-up mean')}"
    rec.field = "decision"
    outcome = f"{w['candidate']} is chosen" + (" (the simple rule: always the most common fix)" if w.get("reference") else "")
    rec.field = "reason"
    return Parts(result, outcome, f"{rec.rule_sentence('rule')}; floor: {rec.verbatim('floor_rule', 'floor rule')}")


def kg(rec: Recorder, b: Dict[str, Any]) -> Parts:
    """The shape of the knowledge-graph contest: winner, no_method_beats_reference, settings, rule."""
    w = b["winner"]
    rec.field = "result"
    result = (f"best method {w['candidate']}, setting {rec.setting('winner.setting', 'winner setting')}: top-one accuracy {rec.num('winner.top1_pooled', 'winner top-one accuracy')} on "
              f"{rec.num('winner.n_tickets', 'tickets per setting')} tickets; methods compared: {rec.size('settings', 'settings compared')}")
    rec.field = "decision"
    outcome = ("no method beats the reference (always the most common fix): the reference stays" if b.get("no_method_beats_reference")
               else f"{w['candidate']} beats the reference")
    rec.field = "reason"
    return Parts(result, outcome, rec.verbatim("rule", "rule"))


def fusion(rec: Recorder, b: Dict[str, Any]) -> Parts:
    """The shape of the fusion contest: best_fusion_all_rows, passed_all_rows, rule."""
    f = b["best_fusion_all_rows"]
    s, base = f["setting"], "best_fusion_all_rows.all_rows"
    rec.field = "result"
    result = (f"best fusion: {s['method']} on {s['inputs']}; mean ROC-AUC {rec.num(base + '.mean_auc', 'fusion mean ROC-AUC')}, best single detector "
              f"{rec.num(base + '.mean_best_single_auc', 'best single detector')}, gain {rec.num(base + '.gain', 'gain')}, better in {rec.num(base + '.better_folds', 'better folds')} "
              f"of {rec.num(base + '.folds', 'folds')} fold(s)")
    rec.field = "decision"
    outcome = f"A is fitted with {s['method']} on {s['inputs']}; it passed the add-on rule against the best single detector: {yes_no(b.get('passed_all_rows'))}"
    rec.field = "reason"
    return Parts(result, outcome, f"a fusion beats the best single detector only under {rec.rule_sentence('rule')}")


def a_plus_b(rec: Recorder, b: Dict[str, Any]) -> Parts:
    """The shape of the A+B contest: part1.sets, adopted, rule, note."""
    rec.field = "result"
    lines = []
    for name, s in b["part1"]["sets"].items():
        p = f"part1.sets.{name}"
        lines.append(f"score set {name}: mean {rec.metric} with the scores {rec.num(p + '.with_mean', name + ' with')}, without {rec.num(p + '.none_mean', name + ' without')}, "
                     f"gain {rec.num(p + '.gain', name + ' gain')}, better in {rec.num(p + '.better_folds', name + ' better folds')} fold(s), passed: {yes_no(s.get('passed'))}")
    rec.field = "decision"
    outcome = "A+B is adopted" if b.get("adopted") else "A+B is not adopted; B stays"
    rec.field = "reason"
    return Parts("; ".join(lines) if lines else "no score set was tested", outcome, f"{rec.rule_sentence('rule')}; {rec.verbatim('note', 'note')}")


def addons(rec: Recorder, b: Dict[str, Any]) -> Parts:
    """The shape of the add-on contest: groups, kept, rule, default_changed."""
    rec.field = "result"
    lines = []
    for name, g in b["groups"].items():
        p = f"groups.{name}"
        lines.append(f"{name}: gain {rec.num(p + '.gain', name + ' gain')}, better in {rec.num(p + '.better_folds', name + ' better folds')} fold(s), kept: {yes_no(g.get('kept'))}")
    rec.field = "decision"
    outcome = f"groups kept: {list_text(list(b.get('kept', [])))}; the default is {'changed' if b.get('default_changed') else 'unchanged'}"
    rec.field = "reason"
    return Parts("; ".join(lines) if lines else "no group was tested", outcome, rec.rule_sentence("rule"))


def gap(rec: Recorder, b: Dict[str, Any]) -> Parts:
    """The shape of the gap study: designs {name: {all, reference, rule, gain_of_winner_over_reference}}, default_changed, note."""
    rec.field = "result"
    lines, reasons = [], []
    for design, d in b["designs"].items():
        p = f"designs.{design}"
        gaps = [f"gap {rec.num(f'{p}.all[{i}].setting.gap_days', f'{design} gap')}: {rec.num(f'{p}.all[{i}].mean_metric', f'{design} mean')}" + (" (reference)" if e.get("reference") else "")
                for i, e in enumerate(d["all"])]
        lines.append(f"design {design}: " + "; ".join(gaps) + f"; gain of the best over the reference {rec.num(p + '.gain_of_winner_over_reference', design + ' gain')}")
    rec.field = "decision"
    outcome = f"the default gap is {'changed' if b.get('default_changed') else 'unchanged'}"
    rec.field = "reason"
    for design in b["designs"]:
        reasons.append(f"design {design}: {rec.rule_sentence(f'designs.{design}.rule')}")
    return Parts("; ".join(lines), outcome, "; ".join(reasons) + f"; {rec.verbatim('note', 'note')}")


def window(rec: Recorder, b: Dict[str, Any]) -> Parts:
    """The shape of the window study: winner, reference, all, rule, default_changed, note."""
    rec.field = "result"
    entries = [f"window {rec.num(f'all[{i}].setting.window_days', 'window days')} days, minimum {rec.num(f'all[{i}].setting.min_days', 'minimum days')} days: "
               f"{rec.num(f'all[{i}].mean_metric', 'window mean')}" + (" (in use)" if e.get("reference") else "") for i, e in enumerate(b["all"])] if b.get("all") else []
    if not entries:
        entries = [f"window {rec.num('winner.setting.window_days', 'window days')} days, minimum {rec.num('winner.setting.min_days', 'minimum days')} days: "
                   f"{rec.num('winner.mean_metric', 'window mean')}"]
    rec.field = "decision"
    outcome = f"the default look-back window is {'changed' if b.get('default_changed') else 'unchanged'}"
    rec.field = "reason"
    return Parts("; ".join(entries), outcome, f"{rec.rule_sentence('rule')}; {rec.verbatim('note', 'note')}")


def curve(rec: Recorder, b: Dict[str, Any]) -> Parts:
    """The shape of the learning curve: curve [{train_weeks, mean_metric}], changes_setting."""
    rec.field = "result"
    points = [f"{rec.num(f'curve[{i}].train_weeks', 'training weeks') + ' weeks' if p.get('train_weeks') is not None else 'all weeks'}: {rec.num(f'curve[{i}].mean_metric', 'curve mean')}"
              for i, p in enumerate(b["curve"])]
    rec.field = "decision"
    outcome = "a setting changes" if b.get("changes_setting") else "no setting changes"
    return Parts("; ".join(points), outcome, "a learning curve is reported; it is never a reason to change a setting")


def macs(rec: Recorder, b: Dict[str, Any]) -> Parts:
    """The shape of the Mac contest: settings [{candidate, mean_metric}], changes_setting."""
    rec.field = "result"
    lines = [f"{s['candidate']}: {rec.num(f'settings[{i}].mean_metric', s['candidate'] + ' mean')}" for i, s in enumerate(b["settings"])]
    rec.field = "decision"
    outcome = "a setting changes" if b.get("changes_setting") else "no setting changes"
    return Parts("; ".join(lines), outcome, "the same code on the Mac group, with the settings the Windows contest chose; reported beside the Windows result")


def lists(rec: Recorder, b: Dict[str, Any]) -> Parts:
    """The shape of the list-design contest: design_in_use, design_in_use_result, best_by_precision, changed, tie_reason, note."""
    use, best = b["design_in_use"], b["best_by_precision"]
    rec.field = "result"
    result = (f"design in use: {use['cadence']} list of {rec.num('design_in_use.size', 'size')} PCs, horizon {rec.num('design_in_use.horizon', 'horizon')} days, mean precision "
              f"{rec.num('design_in_use_result.mean_metric', 'design in use')}; best precision {rec.num('best_by_precision.mean_metric', 'best precision')} shared by "
              f"{rec.size('best_by_precision.designs', 'designs')} design(s); a winner is claimed: {yes_no(best.get('claimed'))}")
    rec.field = "decision"
    outcome = f"the design in use {'changes' if b.get('changed') else 'stays'}"
    rec.field = "reason"
    reason = rec.verbatim("tie_reason", "tie reason") if b.get("tie_reason") else ""
    return Parts(result, outcome, (reason + " " if reason else "") + rec.verbatim("note", "note"))


def retrieval(rec: Recorder, b: Dict[str, Any]) -> Parts:
    """The shape of the retrieval contest: means {method: {mrr, precision_at_3, ...}}, embeddings_adopted_over_tfidf, best_by_mrr, serving_choice, rule, folds."""
    rec.field = "result"
    lines = [f"{m}: MRR {rec.num(f'means.{m}.mrr', m + ' MRR')}, precision at three {rec.num(f'means.{m}.precision_at_3', m + ' precision at three')}" for m in b["means"]]
    result = "; ".join(lines) + f"; folds: {rec.size('folds', 'folds')}"
    rec.field = "decision"
    outcome = f"served: {b['serving_choice']}; embeddings adopted over TF-IDF: {yes_no(b.get('embeddings_adopted_over_tfidf'))}; best by MRR: {b['best_by_mrr']}"
    rec.field = "reason"
    return Parts(result, outcome, rec.verbatim("rule", "rule"))


def vectordb(rec: Recorder, b: Dict[str, Any]) -> Parts:
    """The shape of the vector-database contest: winner (null when not measured), status, reason, rule."""
    rec.field = "result"
    if b.get("winner"):
        result = "winner " + _winner_line(rec, "winner", b["winner"], "winner mean")
        outcome = f"{b['winner'].get('candidate', 'the index setting')} is chosen"        # a measured index study (hnswlib installed) names the setting, not a candidate
    else:
        result = f"{b.get('status', 'not measured')}: {rec.verbatim('reason', 'reason')}"
        rec.field = "decision"
        outcome = "no index setting is chosen"
    rec.field = "reason"
    return Parts(result, outcome, rec.verbatim("rule", "rule"))


def variants(rec: Recorder, b: Dict[str, Any]) -> Parts:
    """The shape of the variants contest: served, variants, decisions, reason."""
    rec.field = "result"
    means = [f"{n} {rec.num(f'variants.{n}.mean_roc_auc', n + ' mean ROC-AUC')}" for n, v in b.get("variants", {}).items() if v]
    judged = []
    for i, d in enumerate(b.get("decisions", [])):
        p = f"decisions[{i}]"
        judged.append(f"{d['variant']} against {d['against']} by the {d['rule']}: " + (f"gain {rec.num(p + '.gain', 'gain')} (at least {rec.num(p + '.min_gain', 'minimum gain')}), better in "
                      f"{rec.num(p + '.better_folds', 'better folds')} of {rec.num(p + '.folds_better_needed', 'folds needed')} needed: {d['status']}" if d.get("gain") is not None else d["status"]))
    result = "mean ROC-AUC: " + list_text(means, "no variant has a result") + ("; " + "; ".join(judged) if judged else "")
    rec.field = "decision"
    outcome = f"{b['served']} is served" if b.get("served") else "nothing can be served from these results"
    rec.field = "reason"
    return Parts(result, outcome, rec.verbatim("reason", "reason") if b.get("reason") else "")


READERS: Dict[str, Callable[[Recorder, Dict[str, Any]], Parts]] = {
    "selector": selector, "detector": detector, "fix": fix, "kg": kg, "fusion": fusion, "a_plus_b": a_plus_b, "addons": addons, "gap": gap, "window": window, "curve": curve,
    "macs": macs, "lists": lists, "retrieval": retrieval, "vectordb": vectordb, "variants": variants,
}
