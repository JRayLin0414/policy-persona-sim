"""所有送給模型的提示詞（繁體中文）。"""
from __future__ import annotations


def retry_message(error: str) -> dict[str, str]:
    return {"role": "user", "content": f"你上一個回答不符合規定：{error}\n請修正後重新回答，只輸出符合規定的內容。"}


TAG_PERSONAS = "【任務：產生關係人】"
TAG_VOTE0 = "【任務：第 0 次投票】"
TAG_OPENING = "【任務：開場發言】"
TAG_ROUND = "【任務：第 {r} 回合討論】"
TAG_FINAL = "【任務：最終投票】"
TAG_SUMMARY = "【任務：彙整報告】"

from .persona import GROUP_AFFECTED, GROUP_BYSTANDER, GROUP_STAKEHOLDER, group_counts

REALISM_RULE = (
    "你是一般人，不是道德模範。請依照你的自身利益（self_interest）和成見（prejudice）思考與發言；"
    "成見就是你真實的想法，不要替自己加上你沒有的道德高度，不要說教，"
    "也不要用「雖然……但我們都應該尊重……」這種方式收尾。"
    "只有當別人的論點碰到你自己的利益或生活時，你才可能改變看法；空泛的道德呼籲通常打動不了你。")

OPENNESS = {
    1: "你很容易被說動，聽到有道理的論點就願意改變看法。",
    2: "你算是容易被說動的人，好的論點會讓你調整立場。",
    3: "你的立場普通，有說服力的論點會讓你調整。",
    4: "你比較固執，但碰到你自身利益或親身經驗的論點，還是會調整。",
    5: "你非常固執，只有非常有力、直接打中你的論點才會讓你動搖。",
}

LANG_RULE = "所有輸出一律使用繁體中文與台灣用語，不得出現簡體字。"

_SCALE = "1 = 強烈反對、2 = 反對、3 = 中立、4 = 支持、5 = 強烈支持（對整份法案）"


def _system(persona) -> dict[str, str]:
    return {"role": "system", "content": (
        "你正在參與一場政策影響模擬，扮演下面這位社會成員。請完全以他的身分、利益、價值觀、"
        "資訊程度與說話風格思考和發言；不要跳出角色，不要用超出他資訊程度的專業術語，"
        "也不要假裝自己是中立的專家。" + LANG_RULE
        + (REALISM_RULE if persona.group in (GROUP_AFFECTED, GROUP_BYSTANDER) else
           "請依照他的專業訓練與價值觀發言。")
        + "以下是他的人設（SOUL），在整場模擬中固定不變：\n\n"
        + persona.to_markdown())}


def _bill_block(bill: str) -> str:
    return f"以下是要討論的法案全文：\n<<<法案\n{bill}\n法案>>>\n"


def persona_generation(bill: str, k: int) -> list[dict[str, str]]:
    n_stake, n_aff, n_by = group_counts(k)
    return [
        {"role": "system", "content": "你是協助政策承辦人做利害關係人分析的研究助理。只輸出 JSON。" + LANG_RULE},
        {"role": "user", "content": (
            f"{TAG_PERSONAS}\n{_bill_block(bill)}\n"
            f"請找出這份法案會影響到的 {k} 種不同關係人，並為每一種寫一份角色人設。要求：\n"
            f"- {n_stake} 位「{GROUP_STAKEHOLDER}」：執行者、業者、倡議團體或專業人員，"
            "以及至少一個容易被忽略的族群。他們依自己的專業與價值觀看事情。\n"
            f"- {n_aff} 位「{GROUP_AFFECTED}」：沒有代表任何團體、不是專家，但生活會直接被這份法案影響的普通人。\n"
            f"- {n_by} 位「{GROUP_BYSTANDER}」：和這份法案沒有直接利害關係、平常不會關心這個議題的普通人"
            "（不同年齡、職業、地區）。他們在意的是自己的日常（課業、工作、通勤、房租、稅金），"
            "對這件事的印象多半來自新聞標題、社群貼文或生活中的片段經驗。\n"
            "- 一般人與旁觀者要寫得像真實的台灣人，不是道德模範：每個人都有自己的利益盤算與成見，"
            "成見可以不好聽（例如「覺得外勞在火車上很吵」「本國人優先是理所當然」），請用他自己會講的口語寫。\n"
            "- SOUL 只寫處境、利益與成見，不要寫出他支持或反對這份法案；立場讓角色自己推。\n"
            "- 每個角色是一個具體的人，不是抽象團體；身分本身不要用帶貶義的稱呼。\n"
            "- 資訊程度要依身分不同而不同，多數一般人並不熟悉法條。\n"
            f"- 輸出一個剛好有 {k} 個元素的 JSON 陣列，每個元素都是物件，欄位如下（皆為字串，"
            "persuadability 為整數）：\n"
            '  id（英文小寫加連字號，例如 "taxi-driver"）、name（中文身分名稱）、background（年齡、職業、居住狀況）、'
            "interests（這項法案對他的生計、自由、安全的具體影響）、values（價值觀）、red_lines（絕不能接受的事）、"
            "persuadability（說服門檻 1–5，越大越固執）、knowledge（對這類法規懂多少）、speaking_style（說話風格）、"
            f"group（{GROUP_STAKEHOLDER}／{GROUP_AFFECTED}／{GROUP_BYSTANDER} 三選一）、"
            "self_interest（他自己的利益，口語）、prejudice（他真實的成見，口語；專家可寫專業上的偏好）、"
            "notes（其他補充，可空字串）。\n"
            "只輸出 JSON 陣列，不要其他文字。")},
    ]


def vote(bill: str, persona, *, final: bool, history: str | None, own_vote0) -> list[dict[str, str]]:
    if not final:
        body = (f"{TAG_VOTE0}\n{_bill_block(bill)}\n"
                "還沒有任何討論。請以你的身分，獨立判斷你對這份法案的支持程度。\n"
                f"分數：{_SCALE}。\n"
                '只輸出 JSON：{"score": 整數1到5, "reason": "一句話理由"}')
    else:
        body = (f"{TAG_FINAL}\n{_bill_block(bill)}\n"
                f"你在討論前的投票是 {own_vote0.score} 分，理由：「{own_vote0.reason}」。\n" if own_vote0 else
                f"{TAG_FINAL}\n{_bill_block(bill)}\n你在討論前沒有有效投票。\n")
        body += (f"以下是完整的討論紀錄：\n{history}\n\n"
                 "討論結束了。請以你的身分重新投票。" + OPENNESS[persona.persuadability] +
                 "如果討論中有人說中了你在意的事，或讓你看到原本沒想到的後果，就應該調整分數，調整 1 分也算；"
                 "不必為了附和別人而改，也不必為了面子硬撐。\n"
                 f"分數：{_SCALE}。\n"
                 '只輸出 JSON：{"score": 整數1到5, "reason": "一句話理由", '
                 '"changed_because": null 或 {"persuader_id": "說服你的那位角色的 id", "argument": "他的哪個論點"}}\n'
                 "如果分數和討論前不同，changed_because 必須寫出是哪一位（用他的 id，不能是你自己）的哪個論點；"
                 "分數沒變就填 null。")
    return [_system(persona), {"role": "user", "content": body}]


def _speech_rules() -> str:
    return ("規則：用你的口吻說話，500 字左右；不要說出你投了幾分；可以用 id 指名回應其他人。"
            "只輸出你要說的話。")


def opening(bill: str, persona, own_vote0) -> list[dict[str, str]]:
    stance = f"（你剛剛獨立投了 {own_vote0.score} 分，理由：「{own_vote0.reason}」）\n" if own_vote0 else ""
    return [_system(persona), {"role": "user", "content": (
        f"{TAG_OPENING}\n{_bill_block(bill)}\n{stance}"
        "現在是公開討論的開場，請說明你對這份法案的看法：它會怎麼影響你、你擔心或支持什麼。\n"
        + _speech_rules())}]


def discussion(bill: str, persona, own_vote0, history: str, round_no: int) -> list[dict[str, str]]:
    stance = f"（你討論前獨立投了 {own_vote0.score} 分，理由：「{own_vote0.reason}」）\n" if own_vote0 else ""
    return [_system(persona), {"role": "user", "content": (
        f"{TAG_ROUND.format(r=round_no)}\n{_bill_block(bill)}\n{stance}"
        f"以下是到目前為止的討論紀錄：\n{history}\n\n"
        f"現在是第 {round_no} 回合。請回應其他人的論點：你同意誰、反對誰、為什麼；也可以補充新的擔憂或提出修正建議。\n"
        + _speech_rules())}]


def summary(bill: str, personas, history: str, analysis_text: str) -> list[dict[str, str]]:
    roster = "\n".join(f"- {p.id}：{p.name}" for p in personas)
    return [
        {"role": "system", "content": "你是協助政策承辦人的分析師，請客觀整理模擬討論的結果，不要替任何一方背書。" + LANG_RULE},
        {"role": "user", "content": (
            f"{TAG_SUMMARY}\n{_bill_block(bill)}\n參與模擬的角色：\n{roster}\n\n"
            f"討論紀錄：\n{history}\n\nPython 計算的投票統計與警告：\n{analysis_text}\n\n"
            "請用繁體中文 Markdown 寫一份給承辦人的整理，必須剛好包含以下五個二級標題，順序相同：\n"
            "## 各方立場摘要\n## 衝突點\n## 被忽略或聲音最小的族群\n## 旁觀者的反應\n## 修正方向\n"
            f"引用角色時請註明 id。「旁觀者的反應」請說明 group 為「{GROUP_BYSTANDER}」的角色怎麼看這份法案、"
            "哪些論點讓他們動搖（是碰到他們自身利益的論點，還是道德訴求）、哪些完全沒打動他們，以及原因。「被忽略」也要考慮這次模擬中沒有被安排到的族群。"
            "「修正方向」請提出具體的條文或配套修改建議。不要加其他二級標題。")},
    ]
