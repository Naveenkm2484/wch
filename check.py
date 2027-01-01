import html, os, re, time, urllib.parse, urllib.request

SITE = "https://www.hmtwatches.in/"
PRODUCTS = """
1236-hmt-kannadiga-gents-jgsl-01
1237-hmt-kannadiga-gents-jgss-01
1238-hmt-kannadiga-gents-jggg-01
1239-hmt-kannadiga-gents-jggl-01
1244-hmt-kannadiga-gents-jgss-01
1241-hmt-kannadiga-ladies-jlss-01
1254-hmt-kannadiga-ladies-jlgg-01
1177-hmt-womens-gandaberunda-jlsl-01-black
1178-hmt-mens-gandaberunda-jgsl-01
1180-hmt-mens-gandaberunda-jgss-01
1215-hmt-mens-gandaberunda-jggl-01-lbs-1
1249-hmt-mens-gandaberunda-jggl-01-dark-brown-strap
1252-hmt-mens-gandaberunda-jgsl-01-lbs-1
1253-hmt-mens-gandaberunda-jggl-01-black
1274-hmt-womens-gandaberunda-jlgl-01-lbs-3
986-hmt-kohinoor-automatic-maroon
1278-hmt-kohinoor-automatic-light-blue-matte
1262-hmt-mens-tareeq-automatic-ss-black
1263-hmt-mens-tareeq-automatic-ss-turquoise-blue
1264-hmt-mens-tareeq-automatic-ss-white
1246-hmt-pilot-automatic-ls-black-brown-strap
1247-hmt-pilot-automatic-ls-black-black-strap
""".split()
# pages scanned for newly listed matching watches
SCAN = ["", "hmt_premium_watches"]
NEW = r"product-(\d+-[a-z0-9-]*(?:kannadiga|gandaberunda|automatic)[a-z0-9-]*)"

def send(text):
    data = urllib.parse.urlencode({"chat_id": os.environ["TG_CHAT_ID"], "text": text}).encode()
    api = f"https://api.telegram.org/bot{os.environ['TG_TOKEN']}/sendMessage"
    urllib.request.urlopen(api, data, timeout=20)

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore").lower()

def status(page):
    page = re.sub(r"(?s)<!--.*?-->|<script.*?</script>|<style.*?</style>", " ", page)
    text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", page)).split())
    # only the text between the price and the dial colours of the main product
    found = re.findall(r"mrp\W*\d+((?:(?!mrp).){0,200}?)dial colou?r", text)
    if not found:
        return "unknown"
    return "sold out" if re.search("out of stock|coming soon", found[0]) else "IN STOCK"

products = list(PRODUCTS)
for path in SCAN:
    try:
        for slug in re.findall(NEW, fetch(SITE + path)):
            if slug not in products:
                products.append(slug)
    except Exception as e:
        print("scan error:", path, e)

report, failed = [], []
for slug in products:
    url = SITE + "product-" + slug
    try:
        state = status(fetch(url))
    except Exception as e:
        print(slug, e)
        state = "unknown"
    print(slug, "-", state)
    report.append(f"{slug}: {state}")
    if state == "IN STOCK":
        send("HMT IN STOCK! " + url)
    elif state == "unknown":
        failed.append(slug)
    time.sleep(1)

if os.environ.get("EVENT") == "workflow_dispatch":
    send("Test report\n" + "\n".join(report)[:3900])
if failed:
    raise SystemExit("Could not read: " + ", ".join(failed))
