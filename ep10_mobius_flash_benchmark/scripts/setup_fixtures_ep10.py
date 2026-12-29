# -*- coding: utf-8 -*-
"""Generate locked deterministic benchmark fixtures for EP10 (MOBIUS-1 Flash)."""
from __future__ import annotations

import json
from pathlib import Path

FIX = Path(r"<EP10_ROOT>\02_assets\fixtures")
FIX.mkdir(parents=True, exist_ok=True)

# 1. ~2000-token English document (for 1 / 64 / 1024 concurrency test matching official ~2000-token baseline)
PARAS = [
    "Incident Report Q4-2026-8841: On December 18, 2026 at 09:14 UTC, customer ACME Robotics (account tier: Enterprise, billing ID INV-99210) reported that batch shipment #SHP-44102 arrived in Hamburg with three cracked optical sensor housings out of twelve ordered units. The customer requested an expedited replacement before December 24 for a factory line cutover, or a full refund of 18,640 EUR.",
    "Support Triage Summary: Ticket was initially misrouted to Billing because the subject line contained the invoice number INV-99210. After 14 hours with no response, the account manager escalated to Operations with priority P1. Warehouse telemetry confirmed pallet #P-88 suffered a 4.2G shock event during transit between Rotterdam and Hamburg.",
    "Security & Compliance Audit Note: Attached to the ticket was a server log snippet containing a test IP 192.0.2.44 and a placeholder contact jana.voss@example.org. No real production credentials, private keys, or payment card numbers were exposed. Automated DLP scanner flagged the log as safe for internal archival.",
    "Infrastructure Monitoring Context: Separate from the shipment ticket, the regional monitoring node reported that backup host eu-bak-02 missed two consecutive Restic snapshots over the past 52 hours, exceeding the 26-hour freshness threshold. Primary database cluster eu-db-01 remained healthy at 14 ms p95 latency and 99.98% uptime.",
    "Vendor & Cost Ledger Update: Cloud GPU compute spend for the quarterly evaluation rose by 18% due to an idle RTX 5090 instance left running for 2 hours after a stalled container build. Finance approved a strict auto-shutdown policy requiring idle termination after 15 minutes and budget alerts at 80% threshold.",
]
DOC_2000 = "\n\n".join(PARAS * 7)  # ~2000 tokens
(FIX / "doc_2000tok_en.txt").write_text(DOC_2000, encoding="utf-8")

# 2. 100 Ground-Truth English Questions (50 noul + 30 choice + 20 score)
EN_100: list[dict] = []

# 50 Yes/No (noul) across realistic support/ops/finance/security messages
NOUL_SAMPLES = [
    ("My laptop arrived with a shattered screen and won't boot. Refund me now.", "Is the customer requesting a refund?", True),
    ("Just wanted to say thanks, the replacement cable works great!", "Is the customer complaining?", False),
    ("Invoice #4421 was charged twice on my Visa card yesterday.", "Is this a billing issue?", True),
    ("Can you share the API rate limit documentation for v2?", "Is the user asking about shipping?", False),
    ("Our production database has been unreachable for 20 minutes!", "Is this an urgent outage?", True),
    ("Please update our newsletter preferences to monthly digest.", "Is this an urgent outage?", False),
    ("We need delivery before Friday 5 PM or the event is ruined.", "Is there an explicit deadline?", True),
    ("Whenever you get a chance, could you explain how SSO works?", "Is there an explicit deadline?", False),
    ("I forgot my password and locked myself out of the admin portal.", "Is this an account access issue?", True),
    ("The tracking link says delivered, but nothing is at my front door.", "Is this a missing package report?", True),
    ("Order #8812 has been stuck in customs for 9 days.", "Is the item damaged?", False),
    ("This is the third time your app crashed and deleted my draft. Unacceptable!", "Is the user angry?", True),
    ("Hi team, attached is our signed NDA for Q1 onboarding.", "Does the message mention an NDA?", True),
    ("Could we schedule a demo next Tuesday afternoon?", "Is the user asking to cancel?", False),
    ("Cancel my Pro subscription immediately and delete my card.", "Is the user asking to cancel?", True),
    ("The coffee mug came chipped along the handle.", "Is the product physically damaged?", True),
    ("Everything arrived intact and two days early, appreciate it.", "Is the product physically damaged?", False),
    ("Error 502 Bad Gateway appears on every checkout attempt.", "Is checkout failing?", True),
    ("Where can I download my 2025 annual tax receipt?", "Is this a technical bug report?", False),
    ("Your sales rep promised a 20% discount that isn't on the bill.", "Is there a pricing discrepancy?", True),
    ("Our backup cron job hasn't sent a heartbeat in 91 hours.", "Is the backup overdue?", True),
    ("All four servers passed TCP 443 health check under 65 ms.", "Are any servers down?", False),
    ("Please add two more seats to our enterprise workspace.", "Is the customer expanding usage?", True),
    ("Do you support SAML 2.0 with Okta?", "Is this a pre-sales or integration question?", True),
    ("I received size Medium instead of the Large I ordered.", "Did the customer receive the wrong item?", True),
]
# 25 base * 2 variations (inverted/complementary questions) = 50 noul
for idx, (text, q, ans) in enumerate(NOUL_SAMPLES, 1):
    EN_100.append({"id": f"en_noul_{idx:02d}", "type": "noul", "text": text, "instructions": q, "gold": ans})
for idx, (text, q, ans) in enumerate(NOUL_SAMPLES, 26):
    # Second distinct question per text
    q2 = "Does this message require immediate human escalation?" if idx % 2 == 0 else "Is the sender expressing satisfaction?"
    ans2 = (idx % 2 == 0 and any(k in text.lower() for k in ("outage", "unreachable", "crashed", "502", "refund", "cancel", "91 hours", "twice", "ruined"))) or (
        idx % 2 == 1 and any(k in text.lower() for k in ("thanks", "works great", "appreciate it"))
    )
    EN_100.append({"id": f"en_noul_{idx:02d}", "type": "noul", "text": text, "instructions": q2, "gold": ans2})

# 30 Choice (routing / category)
TEAM_CRITERIA = {
    "returns": "Damaged, broken, defective, or wrong goods",
    "shipping": "Delivery status, tracking, customs, or missing parcels",
    "billing": "Invoices, double charges, refunds of fees, or subscriptions",
    "tech_support": "Bugs, crashes, login failures, APIs, or server outages",
}
CHOICE_SAMPLES = [
    ("The glass lamp shade arrived cracked in half.", "returns"),
    ("You billed my credit card twice for invoice #9012.", "billing"),
    ("My package has been stuck at the depot for a week.", "shipping"),
    ("Getting HTTP 500 whenever I call /v1/export.", "tech_support"),
    ("Sent me red sneakers instead of blue.", "returns"),
    ("Need a VAT invoice copy for October.", "billing"),
    ("FedEx says delivered but my porch is empty.", "shipping"),
    ("Two-factor authentication code is never arriving.", "tech_support"),
    ("The power adapter sparks when plugged in.", "returns"),
    ("How do I downgrade from Enterprise to Starter?", "billing"),
    ("Can I change the delivery address before dispatch?", "shipping"),
    ("Desktop client freezes on Windows 11 startup.", "tech_support"),
    ("Missing two screws from the desk assembly kit.", "returns"),
    ("Why is there an unexpected $49 overage charge?", "billing"),
    ("Tracking number shows invalid on carrier site.", "shipping"),
    ("SSL certificate expired on our custom domain.", "tech_support"),
    ("Screen has a vertical dead pixel line out of the box.", "returns"),
    ("Please cancel auto-renewal before next month.", "billing"),
    ("Customs asked for a commercial packing slip.", "shipping"),
    ("Webhook retries are duplicating database rows.", "tech_support"),
    ("The jacket zipper broke on first use.", "returns"),
    ("Update our billing email to finance@example.com.", "billing"),
    ("Will express delivery arrive before Saturday?", "shipping"),
    ("Python SDK throws TimeoutError on large uploads.", "tech_support"),
    ("Received an empty box with torn tape.", "returns"),
    ("Need a refund for accidental annual plan renewal.", "billing"),
    ("Courier left the parcel at the wrong building.", "shipping"),
    ("SSH port 22 connection refused after OS reinstall.", "tech_support"),
    ("Headphones left ear cup produces no sound.", "returns"),
    ("Discount coupon code failed at checkout payment.", "billing"),
]
for idx, (text, gold) in enumerate(CHOICE_SAMPLES, 1):
    EN_100.append({
        "id": f"en_choice_{idx:02d}",
        "type": "choice",
        "text": text,
        "instructions": "Which team should handle this message?",
        "criteria": TEAM_CRITERIA,
        "gold": gold,
    })

# 20 Score (sentiment / urgency 4-level scale)
SCORE_CRITERIA = ["calm", "annoyed", "angry", "furious"]
SCORE_SAMPLES = [
    ("Hi, could you send over the user manual when convenient?", ["calm"]),
    ("Thanks for the quick help yesterday, appreciate it.", ["calm"]),
    ("Just checking if you have an ETA on ticket #102.", ["calm"]),
    ("Hello, I'd like to ask about enterprise pricing.", ["calm"]),
    ("Please update my shipping address for next month.", ["calm"]),
    ("It's been three days with no reply, could someone look at this?", ["annoyed"]),
    ("A bit disappointed the color didn't match the photo.", ["annoyed"]),
    ("The setup instructions were pretty confusing to follow.", ["annoyed"]),
    ("Still waiting on my refund from last Monday.", ["annoyed"]),
    ("Wish the app didn't log me out every single day.", ["annoyed"]),
    ("This is ridiculous, I paid for express and it's already four days late!", ["angry", "furious"]),
    ("Stop sending automated replies and fix my broken account now!", ["angry", "furious"]),
    ("Worst customer service I have dealt with all year.", ["angry", "furious"]),
    ("You overcharged me $200 and nobody answers the phone!", ["angry", "furious"]),
    ("Your update wiped out two hours of my work, fix it immediately!", ["angry", "furious"]),
    ("TOTAL SCAM! I am filing a chargeback and reporting you to regulators TODAY!", ["furious", "angry"]),
    ("I AM DONE WITH THIS GARBAGE COMPANY, GIVE ME MY MONEY BACK RIGHT NOW!!!", ["furious", "angry"]),
    ("Absolute disaster, our entire business is offline because of your incompetence!", ["furious", "angry"]),
    ("Never buying from you again, completely unacceptable trash product!", ["furious", "angry"]),
    ("If this isn't refunded in one hour I am contacting my lawyer!", ["furious", "angry"]),
]
for idx, (text, accepted) in enumerate(SCORE_SAMPLES, 1):
    EN_100.append({
        "id": f"en_score_{idx:02d}",
        "type": "score",
        "text": text,
        "instructions": "How angry is the customer?",
        "criteria": SCORE_CRITERIA,
        "gold_any": accepted,
    })

(FIX / "en_100_questions.json").write_text(json.dumps(EN_100, ensure_ascii=False, indent=2), encoding="utf-8")

# 3. 20 Chinese Email / Support / Ops Items
ZH_CAT = {
    "ops_alert": "服务器宕机、备份失败、端口异常、域名/证书到期告警",
    "billing": "账单扣费、余额不足、续费通知、退款",
    "promo": "广告促销、营销折扣、新闻通讯",
    "support": "普通产品咨询、售后退换或使用问题",
}
ZH_20 = [
    ("【紧急告警】备份节点 bak-02 已超过 72 小时未上报 Restic 快照，请立即排查。", "ops_alert", True),
    ("尊敬的用户，您的 AutoDL 账户余额已不足 10 元，容器将在余额耗尽后自动关机。", "billing", True),
    ("双十二限时狂欢！全场云服务器 1 折起，新用户再送 500 元代金券！", "promo", False),
    ("你好，我刚买的台灯灯罩裂了，麻烦帮我换货或者直接退款。", "support", True),
    ("您的域名 example.com 将于 3 天后到期，未及时续费将被暂停解析。", "ops_alert", True),
    ("每周精选：2026 年最值得关注的十个开源 AI 项目合集。", "promo", False),
    ("2026-12-16 消费账单已生成：5090 容器实例共扣费 21.11 元。", "billing", False),
    ("SSH 登录失败：端口 22 连接被远端主机拒绝，请检查防火墙规则。", "ops_alert", True),
    ("请问你们的监控面板支持导出 CSV 历史记录吗？", "support", False),
    ("黑五返场！买一年送一年，点击立即领取专属优惠码。", "promo", False),
    ("服务器重装 Debian 12 已完成，Web 服务尚未安装，当前仅开放 TCP 22。", "ops_alert", False),
    ("您申请的 299 元订单退款已原路退回，预计 1-3 个工作日到账。", "billing", False),
    ("你们的客户端每次更新都闪退，已经耽误我一上午工作了，赶紧解决！", "support", True),
    ("SSL 证书 example.com 将于 48 小时后失效，自动续签任务失败。", "ops_alert", True),
    ("订阅确认：感谢关注冷启动技术周刊，退订请点底部链接。", "promo", False),
    ("本月信用卡自动扣款失败，请更新支付方式以免服务中断。", "billing", True),
    ("快递显示已签收但我根本没收到货，门卫也说没见到包裹。", "support", True),
    ("节点 hk-01 CPU 负载持续 99% 超过 15 分钟，HTTP 探针超时。", "ops_alert", True),
    ("年终大促最后两小时，存储扩容包低至 5 折，错过再等一年！", "promo", False),
    ("感谢客服耐心解答，按照步骤重设权限后已经恢复正常了。", "support", False),
]
ZH_LIST = [
    {
        "id": f"zh_{i:02d}",
        "text": txt,
        "choice_instructions": "这封中文消息属于哪一类？",
        "choice_criteria": ZH_CAT,
        "gold_choice": cat,
        "urgent_instructions": "这条消息是否需要人工立刻跟进处理？",
        "gold_urgent": urg,
    }
    for i, (txt, cat, urg) in enumerate(ZH_20, 1)
]
(FIX / "zh_20_questions.json").write_text(json.dumps(ZH_LIST, ensure_ascii=False, indent=2), encoding="utf-8")

# 4. Exact 64-question set for 3-way comparison (first 34 noul + 30 choice from EN_100)
CMP_64 = EN_100[:34] + [x for x in EN_100 if x["type"] == "choice"][:30]
assert len(CMP_64) == 64
(FIX / "compare_64_questions.json").write_text(json.dumps(CMP_64, ensure_ascii=False, indent=2), encoding="utf-8")

print(f"FIXTURES_READY | doc_chars={len(DOC_2000)} | en_100={len(EN_100)} | zh_20={len(ZH_LIST)} | cmp_64={len(CMP_64)}", flush=True)
