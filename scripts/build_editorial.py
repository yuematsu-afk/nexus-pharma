"""Build the static site with only articles whose JST release date has arrived."""
import argparse
import html
import json
from pathlib import Path
import re
import shutil
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://nexus-pharma.sasa-eru.com/'
JST = timezone(timedelta(hours=9))
SOURCES = {
    'ma': [('中小企業庁：中小M&Aガイドライン', 'https://www.chusho.meti.go.jp/zaimu/shoukei/m_and_a_guideline.html')],
    'guarantee': [('中小企業庁：経営者保証', 'https://www.chusho.meti.go.jp/kinyu/keieihosyou/index.html')],
    'privacy': [('個人情報保護委員会：事業承継に伴う個人データの提供', 'https://www.ppc.go.jp/all_faq_index/faq4-q303/'), ('個人情報保護委員会：通則編', 'https://www.ppc.go.jp/personalinfo/legal/guidelines_tsusoku/')],
    'remuneration': [('厚生労働省：令和8年度診療報酬改定', 'https://www.mhlw.go.jp/stf/newpage_67729.html')],
}
e = html.escape


def load_articles():
    articles = json.loads((ROOT / 'content/editorial-plan.json').read_text(encoding='utf-8'))
    assert len(articles) == 12, 'Expected twelve articles'
    assert len({a['slug'] for a in articles}) == len(articles), 'Duplicate slug'
    months = {}
    for a in articles:
        assert re.fullmatch(r'[a-z0-9-]+', a['slug'])
        datetime.strptime(a['date'], '%Y-%m-%d')
        assert a['source'] in SOURCES
        assert (ROOT / a['related']).is_file(), a['related']
        assert len(a['sections']) >= 4 and len(a['checklist']) >= 4
        months[a['date'][:7]] = months.get(a['date'][:7], 0) + 1
    assert len(months) == 6 and set(months.values()) == {2}
    return sorted(articles, key=lambda a: a['date'])


def render_article(a):
    url = BASE + a['slug'] + '.html'
    sections = ''.join(f'<section id="part-{i}"><h2>{e(h)}</h2><p>{e(p)}</p></section>' for i, (h, p) in enumerate(a['sections'], 1))
    toc = ''.join(f'<li><a href="#part-{i}">{e(h)}</a></li>' for i, (h, _) in enumerate(a['sections'], 1))
    checklist = ''.join(f'<li>{e(item)}</li>' for item in a['checklist'])
    sources = ''.join(f'<li><a href="{e(u)}">{e(label)}</a></li>' for label, u in SOURCES[a['source']])
    schema = {'@context': 'https://schema.org', '@type': 'Article', 'headline': a['title'], 'description': a['lead'], 'datePublished': a['date'] + 'T09:17:00+09:00', 'dateModified': a['date'] + 'T09:17:00+09:00', 'publisher': {'@type': 'Organization', 'name': 'NexusM&A.Pharma', 'url': BASE}, 'mainEntityOfPage': url}
    structured = json.dumps(schema, ensure_ascii=False).replace('<', '\\u003c')
    return f'''<!DOCTYPE html>
<html lang="ja"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(a['title'])}｜NexusM&amp;A.Pharma</title>
<meta name="description" content="{e(a['lead'])}"><link rel="canonical" href="{url}">
<meta property="og:type" content="article"><meta property="og:site_name" content="NexusM&amp;A.Pharma"><meta property="og:title" content="{e(a['title'])}"><meta property="og:description" content="{e(a['lead'])}"><meta property="og:url" content="{url}"><meta name="twitter:card" content="summary">
<link rel="stylesheet" href="assets/editorial.css"><script src="assets/analytics.js" defer></script><script type="application/ld+json">{structured}</script></head>
<body><header><div class="editorial-wrap"><a class="brand" href="index.html">NexusM&amp;A<span>.Pharma</span></a><nav aria-label="メインナビゲーション"><a href="columns.html">コラム一覧</a><a href="future-consultation.html">将来整理相談</a></nav></div></header>
<main class="editorial-wrap"><article><div class="article-intro"><nav class="breadcrumbs" aria-label="パンくず"><a href="index.html">ホーム</a><span>/</span><a href="columns.html">コラム</a></nav><p class="article-meta">{e(a['category'])} <time datetime="{a['date']}">{a['date']}</time></p><h1>{e(a['title'])}</h1><p class="article-lead">{e(a['lead'])}</p><p class="editorial-note">制度・参考資料の確認日：2026年11月30日。個別の契約・税務・算定要件は最新資料と専門家への確認が必要です。</p></div>
<details class="article-toc"><summary>この記事の目次</summary><ol>{toc}</ol></details>{sections}
<section class="article-check"><h2>相談前の確認リスト</h2><ul>{checklist}</ul></section>
<section><h2>あわせて確認したいこと</h2><p><a href="{e(a['related'])}">関連ガイドを読む</a> ／ <a href="pharmacist-advisor.html">薬剤師代表のプロフィール</a></p><p>本記事は相談前の論点整理を目的に編集したものです。個別案件の価格や成約、法的な結論を保証するものではありません。</p></section>
<aside class="article-consult"><h2>自局の状況に当てはめて整理する</h2><p>売却の意思が固まっていなくても、今の不安と次に確認することから相談できます。</p><a class="article-button" href="index.html?consult=future#contact">将来整理を相談する</a><a href="anonymous-consult.html">薬局名を伏せて相談したい方へ</a></aside>
<section class="article-sources"><h2>参考資料</h2><ul>{sources}</ul><p>本文の比較・チェック項目は、参考資料を踏まえた当社の整理です。</p></section></article></main>
<footer><div class="editorial-wrap"><a href="columns.html">コラム一覧へ</a><a href="privacy.html">プライバシーポリシー</a><p>© SASAERU LLC. NexusM&amp;A.Pharma</p></div></footer></body></html>'''


def build(output, as_of):
    output = output.resolve()
    if output == ROOT or ROOT in output.parents and output.name not in ('_site', '_preview', '_test-site'):
        raise ValueError('Use a dedicated _site, _preview or _test-site directory')
    output.mkdir(parents=True, exist_ok=True)
    for f in output.glob('*.html'):
        f.unlink()
    for f in ROOT.glob('*'):
        if f.is_file() and (f.suffix == '.html' or f.name in ('CNAME', 'robots.txt', 'sitemap.xml', 'llms.txt', 'site-context.txt')):
            shutil.copy2(f, output / f.name)
    shutil.copytree(ROOT / 'assets', output / 'assets', dirs_exist_ok=True)
    articles = [a for a in load_articles() if a['date'] <= as_of]
    for a in articles:
        (output / (a['slug'] + '.html')).write_text(render_article(a), encoding='utf-8')
    cards = ''.join(f'<a class="article-card" href="{a["slug"]}.html"><div class="meta"><span class="cat">{e(a["category"])}</span><time datetime="{a["date"]}">{a["date"]}</time></div><h2>{e(a["title"])}</h2><p>{e(a["lead"])}</p></a>' for a in reversed(articles))
    block = f'<section class="wrap" aria-label="新着コラム"><h2>新着コラム</h2><div class="article-grid">{cards}</div></section>' if cards else ''
    listing = (output / 'columns.html').read_text(encoding='utf-8')
    assert listing.count('<!-- scheduled-articles -->') == 1
    (output / 'columns.html').write_text(listing.replace('<!-- scheduled-articles -->', block), encoding='utf-8')
    ns = 'http://www.sitemaps.org/schemas/sitemap/0.9'
    ET.register_namespace('', ns)
    tree = ET.parse(output / 'sitemap.xml')
    for a in articles:
        entry = ET.SubElement(tree.getroot(), f'{{{ns}}}url')
        ET.SubElement(entry, f'{{{ns}}}loc').text = BASE + a['slug'] + '.html'
        ET.SubElement(entry, f'{{{ns}}}lastmod').text = a['date']
    if articles:
        for entry in tree.getroot():
            if entry.findtext(f'{{{ns}}}loc') == BASE + 'columns.html':
                lastmod = entry.find(f'{{{ns}}}lastmod')
                lastmod.text = max(lastmod.text or '', articles[-1]['date'])
    tree.write(output / 'sitemap.xml', encoding='utf-8', xml_declaration=True)
    (output / '.nojekyll').touch()
    return [a['slug'] for a in articles]


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', default=str(ROOT / '_site'))
    parser.add_argument('--as-of', default=datetime.now(JST).date().isoformat())
    parser.add_argument('--record', action='store_true')
    args = parser.parse_args()
    datetime.strptime(args.as_of, '%Y-%m-%d')
    published = build(Path(args.output), args.as_of)
    if args.record:
        (ROOT / 'content/published.json').write_text(json.dumps(published, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'as_of': args.as_of, 'published': len(published), 'output': args.output}))
