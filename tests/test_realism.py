"""寫實角色：三群角色、成見與自身利益、旁觀者報告。"""
import json

import pytest

from helpers import make_persona
from policysim import prompts
from policysim.persona import (GROUP_AFFECTED, GROUP_BYSTANDER, GROUP_STAKEHOLDER, REVIEW_CHECKLIST, Persona,
                               group_counts)
from policysim.report import DISCLAIMER, REQUIRED_SUMMARY_SECTIONS, analyze, render_report
from policysim.rules import Citation, Vote
from policysim.simulation import SimResult, _parse_personas


def test_group_counts():
    assert group_counts(20) == (8, 6, 6)
    assert group_counts(6) == (2, 2, 2)
    assert sum(group_counts(1)) == 1


def test_new_fields_roundtrip_and_old_souls_still_load():
    p = make_persona(group=GROUP_BYSTANDER, self_interest="車廂不要那麼擠", prejudice="覺得外勞很吵")
    assert Persona.from_markdown(p.to_markdown()) == p
    old = make_persona().to_markdown().replace("group: ''\n", "").replace("self_interest: ''\n", "")
    old = old.replace("prejudice: ''\n", "")
    assert Persona.from_markdown(old).group == ""


def test_invalid_group_rejected():
    d = json.loads(json.dumps([{"id": "a", "name": "n", "background": "b", "interests": "i", "values": "v",
                                "red_lines": "r", "persuadability": 3, "knowledge": "k", "speaking_style": "s",
                                "group": "路人", "self_interest": "x", "prejudice": "y"}]))
    with pytest.raises(ValueError, match="group"):
        _parse_personas(json.dumps(d, ensure_ascii=False), 1)


def test_generation_prompt_asks_for_bystanders_without_fixed_stance():
    text = prompts.persona_generation("法案", 20)[1]["content"]
    assert "8 位「利害關係人」" in text and "6 位「受影響的一般人」" in text and "6 位「旁觀者」" in text
    assert "prejudice" in text and "self_interest" in text
    assert "不要寫出他支持或反對" in text


def test_realism_rule_only_for_ordinary_people():
    for g in (GROUP_BYSTANDER, GROUP_AFFECTED):
        assert "不是道德模範" in prompts.opening("法案", make_persona(group=g), None)[0]["content"]
    assert "不是道德模範" not in prompts.opening("法案", make_persona(group=GROUP_STAKEHOLDER), None)[0]["content"]


def test_summary_has_bystander_section_before_amendments():
    assert REQUIRED_SUMMARY_SECTIONS.index("## 旁觀者的反應") == REQUIRED_SUMMARY_SECTIONS.index("## 修正方向") - 1


def test_report_lists_bystanders_and_who_moved_them():
    student = make_persona(id="student", name="電機系學生", group=GROUP_BYSTANDER)
    nurse = make_persona(id="nurse", name="護理師", group=GROUP_STAKEHOLDER)
    r = SimResult(personas=[student, nurse], vote0={"student": Vote(5, "r"), "nurse": Vote(1, "r")},
                  openings={"student": "煩", "nurse": "遣返後馬上遞補新移工，車上人數一樣多"}, rounds=[],
                  final={"student": Vote(4, "r", Citation("nurse", "遣返後馬上遞補新移工，車上人數一樣多")),
                         "nurse": Vote(1, "r")})
    summary = "\n".join(f"{h}\nx" for h in REQUIRED_SUMMARY_SECTIONS)
    md = render_report(bill_title="t", meta={}, analysis=analyze(r), summary_md=summary, summary_missing=[])
    section = md[md.index("## 旁觀者投票"):md.index("## 旁觀者的反應")]
    assert "student（電機系學生）" in section and "nurse（護理師）" in section and "車上人數一樣多" in section


def test_disclaimer_and_checklist_mention_prejudice():
    assert "成見" in DISCLAIMER
    assert "旁觀者" in REVIEW_CHECKLIST and "道德模範" in REVIEW_CHECKLIST


def test_final_vote_prompt_states_openness_by_persuadability():
    from policysim.rules import Vote
    easy = prompts.vote("法案", make_persona(persuadability=1), final=True, history="h", own_vote0=Vote(3, "r"))
    hard = prompts.vote("法案", make_persona(persuadability=5), final=True, history="h", own_vote0=Vote(3, "r"))
    e, h = easy[1]["content"], hard[1]["content"]
    assert "很容易被說動" in e and "非常固執" in h
    assert "調整 1 分也算" in e
    assert "只有在真的被說服時" not in e
