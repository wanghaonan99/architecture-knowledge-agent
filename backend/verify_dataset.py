# -*- coding: utf-8 -*-
"""最终数据质量验证"""
import json

base = r'D:\architecture-knowledge-agent-RAG\backend\knowledge_dataset'
stats = json.load(open(base + r'\GB50016_stats.json', encoding='utf-8'))
sections = json.load(open(base + r'\GB50016_sections.json', encoding='utf-8'))
articles = json.load(open(base + r'\GB50016_articles.json', encoding='utf-8'))
tables = json.load(open(base + r'\GB50016_tables.json', encoding='utf-8'))
chunks = json.load(open(base + r'\GB50016_chunks.json', encoding='utf-8'))

print('=== Stats ===')
for k, v in stats.items():
    if isinstance(v, (int, str)):
        print('  {}: {}'.format(k, v))

print()
print('=== 1) 合并后的表 3.1.1（原 p26 + p27 续表）===')
t = next(x for x in tables if x.get('table') == '3.1.1')
print('page:', t['page'], '->', t.get('page_end'))
print('text 长度:', len(t['text']))
print(t['text'][:400])
print('...')
print(t['text'][-250:])
print()

print('=== 2) 表格编号分布检查（前 20）===')
for t in tables[:20]:
    print('  {} | p{} | {}'.format(t.get('table'), t['page'], (t.get('caption') or '')[:30]))
print('  ... 共', len(tables), '个表格')

print()
print('=== 3) 关联表格抽样：3.1.1 条文 ===')
a = next(x for x in articles if x['id'] == 'article_3.1.1')
print('related_tables:', a.get('related_tables'))
print()

print('=== 4) 所有 chunk id 唯一性 ===')
ids = [c['id'] for c in chunks]
assert len(ids) == len(set(ids)), 'chunk id 有重复!'
print('  OK:', len(ids), '个唯一 id')

print('=== 5) 条文抽样：3.2.1（引用表3.2.1）===')
a = next(x for x in articles if x['id'] == 'article_3.2.1')
print('  chapter:', a['chapter'], '| section:', a['section'])
print('  text:', a['text'][:100])

print()
print('=== 6) 无章节归属的条文（应为 0）===')
nochap = [x for x in articles if x['kind'] == 'text' and not x['chapter']]
print('  ', len(nochap))

print()
print('=== 7) 无小节归属的正文条文（附录等，应很少）===')
nsec = [x for x in articles if x['kind'] == 'text' and not x['section']]
print('  ', len(nsec), '条')
for x in nsec[:10]:
    print('    ', x['id'], '|', x['text'][:50].replace('\n', ' '))
