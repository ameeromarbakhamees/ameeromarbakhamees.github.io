#!/bin/sh
# يقصّ الخطوط على حروف الموقع وحدها. الأصول الكاملة في fonts-full/ (خارج git).
# شغّله بعد build.py متى أضفت نصًّا فيه حرف جديد.
set -e
cd "$(dirname "$0")"
python3 - <<'PY'
import io, re, glob
chars=set()
for f in ['index.html','404.html'] + glob.glob('f/*/index.html') + glob.glob('n/*/index.html'):
    s=io.open(f,encoding='utf-8').read()
    s=re.sub(r'<style.*?</style>|<script.*?</script>','',s,flags=re.S)
    chars |= set(re.sub(r'<[^>]+>',' ',s))
for f in glob.glob('data/*.json'):
    chars |= set(io.open(f,encoding='utf-8').read())
chars |= set('ـ0123456789٠١٢٣٤٥٦٧٨٩ ')
io.open('/tmp/subset-chars.txt','w',encoding='utf-8').write(''.join(sorted(c for c in chars if ord(c)>31)))
PY
for f in fonts-full/*.woff2; do
  python3 -m fontTools.subset "$f" --text-file=/tmp/subset-chars.txt \
    --layout-features='*' --flavor=woff2 --output-file="fonts/$(basename "$f")"
done
echo "قُصّت الخطوط: $(du -sh fonts | cut -f1)"
