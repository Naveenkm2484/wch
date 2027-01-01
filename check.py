import html, json, os, re, time, urllib.parse, urllib.request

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
# product links from other shops
OTHER = [
    "https://kalawatches.com/products/warli-art-edition-terracotta",
]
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

def other_status(url):
    # Shopify shops publish stock as data at <product link>.js
    try:
        data = json.loads(urllib.request.urlopen(urllib.request.Request(
            url + ".js", headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read())
        return "IN STOCK" if data["available"] else "sold out"
    except Exception as e:
        print("no shop data:", e)
    # otherwise use the availability tags inside the page
    tags = set(re.findall(r"schema\.org/(instock|outofstock|soldout)", fetch(url)))
    if tags == {"instock"}:
        return "IN STOCK"
    return "sold out" if tags and "instock" not in tags else "unknown"

products = list(PRODUCTS)
for path in SCAN:
    try:
        for slug in re.findall(NEW, fetch(SITE + path)):
            if slug not in products:
                products.append(slug)
    except Exception as e:
        print("scan error:", path, e)

try:
    with open("state.json") as f:
        alerted = set(json.load(f))
except FileNotFoundError:
    alerted = set()

report, failed = [], []
watches = [(slug, SITE + "product-" + slug, False) for slug in products]
watches += [(url.rsplit("/", 1)[-1], url, True) for url in OTHER]
for name, url, other in watches:
    try:
        state = other_status(url) if other else status(fetch(url))
    except Exception as e:
        print(name, e)
        state = "unknown"
    print(name, "-", state)
    report.append(f"{name}: {state}")
    if state == "IN STOCK":
        send("IN STOCK! " + url)
    elif state == "unknown":
        failed.append(name)
    time.sleep(1)

if os.environ.get("EVENT") == "workflow_dispatch":
    send("Test report\n" + "\n".join(report)[:3900])
if failed:
    raise SystemExit("Could not read: " + ", ".join(failed))
