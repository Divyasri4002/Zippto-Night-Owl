import duckdb
c=duckdb.connect('z.db')
for f in ['../sql/01_clean.sql','../sql/02_questions.sql']:
    for s in open(f).read().split(';'):
        if s.strip():
            r=c.execute(s)
            if s.split('\n',2)[1 if s.startswith('\n') else 0].startswith('--Q') or '--Q' in s: print(r.df().to_string(index=False))
