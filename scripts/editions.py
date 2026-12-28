import datetime
import html
import json
import os
import subprocess
import sys
from pathlib import Path

from report_mail_utils import validate_hydrogen_snapshot

esc = html.escape
parts = []
def section(title, text):
    parts.append(f"<h2>{esc(title)}</h2><p>{esc(text).replace(chr(10), '<br>')}</p>")

if sys.argv[1] == "home":
    from playwright.sync_api import sync_playwright
    from urllib.parse import urlsplit

    issue = datetime.date.fromisoformat(os.environ["ISSUE_DATE"])
    home = "https://xie-l.github.io/"

    def safe_link(anchor):
        url = anchor.get_attribute("href") or ""
        if not url.startswith("https://") or not urlsplit(url).hostname:
            raise ValueError("无效的原文链接")
        return f'<a style="color:#195f92" href="{esc(url)}">{esc(anchor.inner_text().strip())}</a>'

    with sync_playwright() as driver:
        browser = driver.chromium.launch()
        page = browser.new_page(timezone_id="Asia/Shanghai")
        page.goto(home, wait_until="domcontentloaded")
        page.set_default_timeout(8000)
        # Read only the lesson. A resource directory never counts as content.
        card = page.locator("main #daily-open, main #daily-lesson-slot.fallback").first
        card.wait_for()
        title = card.locator("h1,h2").first.inner_text().strip()
        stamp = card.locator(".do-kicker, small").first.inner_text()
        core = card.locator(".do-core, p strong").first.inner_text().strip()
        blocks = []
        for heading in card.locator("h3").all():
            label = heading.inner_text().strip()
            detail = heading.locator("xpath=following-sibling::p[1]").inner_text().strip()
            if label and detail:
                blocks.append(f'<h3 style="font-size:16px;margin:18px 0 4px">{esc(label)}</h3>'
                              f'<p style="margin:0">{esc(detail)}</p>')
        if (issue.isoformat() not in stamp or not title or len(core) < 12
                or "加载中" in core or len(blocks) < 3):
            raise ValueError("每日一课日期不符或正文不完整，拒绝投递")
        lesson_id = card.get_attribute("data-lesson") or ""
        library = home + "growth/lessons.html"
        review = ""
        if lesson_id.isascii() and lesson_id.replace("-", "").isalnum():
            review = f'<p><a href="{library}#{lesson_id}">复习本课与自测</a>　<a href="{library}">查找全部课程</a></p>'
        source = safe_link(card.locator(".do-source a, a[href^='https://']").first)
        parts.append(f"""<main style="max-width:620px;margin:auto;padding:20px;color:#183347;font:16px/1.7 system-ui,sans-serif;overflow-wrap:anywhere">
<p style="color:#11645e;border-bottom:2px solid #17766b;padding-bottom:10px">求索　/　每日一课　·　{issue}</p>
<h2>{esc(title)}</h2>
<p style="padding:12px 16px;border-left:4px solid #17766b;background:#edf7f5;color:#143e3c"><strong>{esc(core)}</strong></p>
{''.join(blocks)}
<p>参考资料　{source}</p>{review}""")
        news = []
        for row in page.locator("main #brief-news p").all()[:3]:
            meta = row.locator("small").inner_text().strip()
            try:
                published = datetime.date.fromisoformat(meta.split(" · ")[1])
                if 0 <= (issue - published).days <= 7:
                    news.append(f'<p><small>{esc(meta)}</small><br>{safe_link(row.locator("a"))}</p>')
            except (ValueError, IndexError):
                continue
        if news:
            parts.append('<h2 style="font-size:20px;border-top:1px solid #dde6eb;padding-top:18px">行业速览</h2>')
            parts.extend(news)
        parts.append(f'<p><a href="{home}">打开主页</a>　<a href="{home}growth/#curated">专业知识库</a></p></main>')
        browser.close()
else:
    url = "https://raw.githubusercontent.com/xie-l/xie-l.github.io/main/data/news.json"
    data = json.loads(subprocess.check_output(["curl","-fsSL","--retry","3",url]))
    updated, items = validate_hydrogen_snapshot(data, max_age_hours=24)
    section("行业动态", "采集时间："+updated.strftime("%Y-%m-%d %H:%M UTC"))
    print(f"Validated {len(items)} unique hydrogen articles; source age is within 24 hours.")
    import re
    for item in items:
        section(item.get("title_cn") or item["title"],html.unescape(re.sub("<[^>]+>","",item.get("description",""))) + "\n" + item["link"])
    day = datetime.date.fromisoformat(os.environ["ISSUE_DATE"]).toordinal()
    angles = [
        ("最低稳定负荷","反推合成装置低负荷时的逐小时耗氢量，比较电解槽最低产量，找出供过于求的时段。","预测偏差","用实际出力替换日前预测，重算储氢余量，记录首次无法满足需求的小时。"),
        ("检修窗口","将化工装置的检修日历与制氢计划对齐，估算停产期间仍需消纳的氢量。","错峰维护","比较同时检修和轮换检修对库存低点、弃电量的影响。"),
        ("交付承诺","把月度订单拆成不可延期与可调整的批次，分别评估缺氢代价。","滚动排产","每次预测更新只调整尚未锁定的生产批次，观察是否减少反复启停。"),
        ("缓冲库存","按连续低风低光小时数估算可用库存，而非只看储罐标称容量。","备用策略","比较提前备氢与临时外购对连续交付的影响。"),
        ("用氢品质","分别列出各用氢单元的纯度与压力要求，检查总产氢量之外的交付瓶颈。","辅助设备","将压缩和净化环节纳入同一供需时间表，检查是否出现氢量够而交付不足。"),
        ("合同柔性","衡量允许延后一个班次交货能释放多少负荷调节空间。","成本边界","将启停损耗和延期交货成本计入低价电时段的排产比较。"),
        ("物料平衡","把制氢量换算为可支持的化工产品产量，再与实际订单对表。","联合复盘","用小时级缺供、弃电和库存变化复盘昨日计划，区分预测问题与设备约束。")]
    a,b,c,d = angles[day % len(angles)]
    case = items[(day//len(angles)) % len(items)].get("title_cn") or items[(day//len(angles)) % len(items)]["title"]
    section("化工负荷端对制氢的耦合需求",f"今日对照报道：{case}\n观察角度：{a}。{b}这是分析问题，报道未披露的参数需另行核实。")
    section("波动情况下如何实现一体化的生产运营",f"今日运营推演：{c}。{d}")
Path(os.environ["RUNNER_TEMP"],"mail.html").write_text("<html><body>"+ "".join(parts)+"</body></html>")
