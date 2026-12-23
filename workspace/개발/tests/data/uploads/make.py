"""문서 등록 · 표 정의 시험이 올리는 파일(정상 · 깨진 글자 · 표 · 못 읽는 형식)을 이 폴더에 다시 만든다: python make.py. Windows 의 맑은 고딕 · 바탕과 pymupdf 가 있어야 한다.
만든 파일이 저장소에 있으므로 시험은 이것을 부르지 않는다 — 파일을 더하거나 고칠 때만 쓴다."""
import io, pathlib, zipfile, pymupdf
O = pathlib.Path(__file__).parent
FONT = 'C:/Windows/Fonts/malgun.ttf'
def put(name, raw): (O / name).write_bytes(raw); print(name, len(raw))

# 표가 있는 쪽: 점검표 4열(가운데 칸이 빈 줄이 있다) — 1쪽은 줄글, 2쪽이 표
def table_pdf():
    d = pymupdf.open(); font = dict(fontname='mg', fontfile=FONT)
    p = d.new_page(); p.insert_text((50, 60), ['1. 정기 점검', '점검자는 아래 표의 항목을 차례로 확인한다.', '기준을 벗어나면 설비보전팀장에게 알린다.'], fontsize=11, **font)
    p = d.new_page(); p.insert_text((50, 60), '2. 점검표', fontsize=11, **font)
    rows = [('항목', '기준', '주기', '담당'), ('작동유 온도', '55 ℃ 이하', '', '운전원'), ('토출 압력', '', '매일', '운전원'), ('팬 진동', '0.9 mm/s 미만', '매주', '보전 담당')]
    xs, y0, h = [50, 180, 310, 420, 540], 80, 26
    for i in range(len(rows) + 1): p.draw_line((xs[0], y0 + i * h), (xs[-1], y0 + i * h))
    for x in xs: p.draw_line((x, y0), (x, y0 + len(rows) * h))
    for i, r in enumerate(rows):
        for j, t in enumerate(r):
            if t: p.insert_text((xs[j] + 6, y0 + i * h + 17), t, fontsize=10, **font)
    p.insert_text((50, 230), '표의 값은 여름철 기준이다.', fontsize=11, **font)
    d.subset_fonts(); return d.tobytes(garbage=3, deflate=True)
put('표있음.pdf', table_pdf())

# 글꼴을 심지 않은 한글 PDF — 글자표 이름마다 한 벌(본문 바이트를 그 글자표의 방식으로 적는다)
LINES = ['유온이 55도를 넘으면 냉각 팬을 확인한다', '팬 벨트가 늘어졌으면 교체한다', '설비보전팀장에게 알린다']
def cid_pdf(encoding, codec, ordering='Korea1'):
    def obj(n, body): return b'%d 0 obj\n' % n + body + b'\nendobj\n'
    content = b'BT /F1 12 Tf 50 780 Td 18 TL ' + b' '.join(b'<' + l.encode(codec).hex().encode() + b'> Tj T*' for l in LINES) + b' ET'
    objs = [b'<< /Type /Catalog /Pages 2 0 R >>', b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
            b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>',
            b'<< /Length %d >>\nstream\n' % len(content) + content + b'\nendstream',
            b'<< /Type /Font /Subtype /Type0 /BaseFont /HYSMyeongJo-Medium /Encoding /%s /DescendantFonts [6 0 R] >>' % encoding.encode(),
            b'<< /Type /Font /Subtype /CIDFontType0 /BaseFont /HYSMyeongJo-Medium /CIDSystemInfo << /Registry (Adobe) /Ordering (%s) /Supplement 1 >> /DW 1000 >>' % ordering.encode()]
    out, at = b'%PDF-1.4\n', []
    for n, b in enumerate(objs, 1): at.append(len(out)); out += obj(n, b)
    x = len(out); out += b'xref\n0 %d\n0000000000 65535 f \n' % (len(objs) + 1) + b''.join(b'%010d 00000 n \n' % a for a in at)
    return out + b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF' % (len(objs) + 1, x)
for enc, codec in (('KSCms-UHC-H', 'cp949'), ('KSC-EUC-H', 'euc_kr'), ('KSCpc-EUC-H', 'euc_kr'), ('KSC-Johab-H', 'johab'), ('UniKS-UTF16-H', 'utf-16-be'), ('UniKS-UCS2-H', 'utf-16-be'), ('KSC-Unknown-H', 'cp949')):
    put(f'글자표_{enc}.pdf', cid_pdf(enc, codec))

# 대응표가 없는 PDF: 3쪽 가운데 2쪽만 깨짐
def partly():
    d = pymupdf.open()
    for i in range(3):
        p = d.new_page(); p.insert_text((40, 60), [f'{i + 1}.{l} 작동유 온도가 55 ℃를 넘으면 냉각 팬을 확인한다' for l in range(6)], fontsize=10, fontname=f'm{i}', fontfile=FONT if i != 1 else 'C:/Windows/Fonts/batang.ttc')
    d.subset_fonts(); page = d[1]
    for x, *_ in page.get_fonts(): d.xref_set_key(x, 'ToUnicode', 'null')
    return d.tobytes(garbage=3, deflate=True)
put('둘째쪽깨짐.pdf', partly())

text = '# 유압 점검 지침\n\n## 1. 확인\n1. 작동유 온도가 55 ℃를 넘으면 냉각 팬을 확인한다.\n'
put('메모장유니코드.txt', b'\xff\xfe' + text.encode('utf-16-le')); put('유니코드빅.txt', b'\xfe\xff' + text.encode('utf-16-be'))
put('옛한글.txt', text.replace('℃', '도').encode('cp949')); put('깨진채저장.txt', text.encode('cp949', 'replace').decode('utf-8', 'replace').encode())
put('유니코드표시없음.txt', text.encode('utf-16-le'))
put('한글.hwp', b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1' + b'\0' * 400); put('이름만.pdf', b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1' + b'\0' * 400)
def z(names):
    b = io.BytesIO(); f = zipfile.ZipFile(b, 'w'); [f.writestr(n, t) for n, t in names.items()]; f.close(); return b.getvalue()
put('워드.docx', z({'[Content_Types].xml': '<x/>', 'word/document.xml': '<w/>'})); put('엑셀.xlsx', z({'[Content_Types].xml': '<x/>', 'xl/workbook.xml': '<w/>'}))
put('한글.hwpx', z({'mimetype': 'application/hwp+zip', 'Contents/section0.xml': '<x/>'}))
put('빈.md', b''); put('공백만.md', b'  \n\n')

# 표 정의
PG = '''-- MES: 생산 지시
create table work_orders ( -- MES: 생산 지시
  id bigint primary key, -- 번호
  equipment text references assets(code), -- 설비 코드
  due_at timestamptz, -- 납기
  qty numeric(10,2) -- 수량
);
comment on column work_orders.qty is '주문 수량(개)';
'''
put('pg_cp949.sql', PG.encode('cp949'))
put('mysql.sql', '''CREATE TABLE `work_orders` (\n  `id` int(11) NOT NULL AUTO_INCREMENT COMMENT '번호',\n  `qty` decimal(10,2) DEFAULT NULL COMMENT '수량',\n  PRIMARY KEY (`id`)\n) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='작업 지시';\n'''.encode())
put('mssql.sql', '''USE [MES]\nGO\nSET ANSI_NULLS ON\nGO\nCREATE TABLE [dbo].[WorkOrders](\n\t[Id] [int] IDENTITY(1,1) NOT NULL,\n\t[Qty] [decimal](10, 2) NULL,\n CONSTRAINT [PK_WO] PRIMARY KEY CLUSTERED ([Id] ASC)\n) ON [PRIMARY]\nGO\n'''.encode('utf-16'))
put('oracle.sql', '''  CREATE TABLE "MES"."WORK_ORDERS"\n   (\t"ID" NUMBER(10,0) NOT NULL ENABLE,\n\t"NAME" VARCHAR2(40 BYTE),\n\t"QTY" NUMBER(10,2)\n   ) SEGMENT CREATION IMMEDIATE\n  PCTFREE 10 TABLESPACE "USERS" ;\n'''.encode())
put('pg_자료섞임.sql', (PG + '''COPY public.work_orders (id, equipment, due_at, qty) FROM stdin;\n1\tHYD-01\t2026-12-01 00:00:00+09\t3.5\n2\tIt's "ok" (가\t\\N\t1\n\\.\n\ncreate table extra ( id int primary key, note text );\n''').encode())
put('pg_일부못읽음.sql', (PG + '''create table part_2026 partition of work_orders for values from ('2026-01-01') to ('2027-01-01');\ncreate table copied as select * from work_orders;\ncreate table ok_two ( id int primary key, note text );\n''').encode())
put('order_items.sql', b'create table order_items ( id int primary key, qty int );\ncreate table systems ( id int primary key, label text );\n')
