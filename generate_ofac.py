"""OFAC SDN 목록에서 디지털 통화(암호화폐) 지갑 주소를 추출해 CSV로 저장한다.

데이터 출처: U.S. Department of the Treasury, OFAC SDN List (공개 정부 자료)
SDN.CSV 의 마지막 열(Remarks)에 "Digital Currency Address - <코인> <주소>" 형태로 기재된다.
Remarks 가 길면 SDN.CSV 에서는 중간에 잘리고, 나머지가 SDN_COMMENTS.CSV 에 이어진다 → 번호(ent_num)로 이어 붙인 뒤 읽는다.
"""
import csv
import io
import re
import sys
import urllib.request

# 위에서부터 차례로 시도한다. 주소가 바뀌면 OFAC Sanctions List Service 페이지에서 확인할 것.
SDN_URLS = [
    "https://sanctionslistservice.ofac.treas.gov/api/PublicationPreview/exports/SDN.CSV",
    "https://www.treasury.gov/ofac/downloads/sdn.csv",
]
COMMENTS_URLS = [
    "https://sanctionslistservice.ofac.treas.gov/api/PublicationPreview/exports/SDN_COMMENTS.CSV",
    "https://www.treasury.gov/ofac/downloads/sdn_comments.csv",
]
OUTPUT = "ofac_sdn_crypto_addresses.csv"
SOURCE = "OFAC SDN"

# 코인별 주소 형식 검사. 형식에 맞지 않는 값(잘린 주소, 다른 체인의 주소 등)은 결과에서 제외하고 개수를 출력한다.
B58 = r"[1-9A-HJ-NP-Za-km-z]"
EVM = re.compile(r"^0x[0-9a-fA-F]{40}$")
TRON = re.compile(rf"^T{B58}{{33}}$")
LEGACY = re.compile(rf"^[13]{B58}{{25,34}}$")
BECH32 = re.compile(r"^(bc1|ltc1)[ac-hj-np-z02-9]{11,87}$")
VALIDATORS = {
    "BTC": [LEGACY, BECH32],
    "LTC": [re.compile(rf"^[LM]{B58}{{25,34}}$"), BECH32],
    "BCH": [re.compile(r"^[qp][a-z0-9]{41}$"), LEGACY],
    "DASH": [re.compile(rf"^X{B58}{{33}}$")],
    "DOGE": [re.compile(rf"^D{B58}{{33}}$")],
    "BTG": [re.compile(rf"^[AG]{B58}{{33}}$")],
    "ZEC": [re.compile(rf"^t1{B58}{{33}}$")],
    "XVG": [re.compile(rf"^D{B58}{{33}}$")],
    "ETH": [EVM],
    "ETC": [EVM],
    "USDC": [EVM, TRON],
    "USDT": [EVM, TRON, LEGACY],
    "TRX": [TRON],
    "BNB": [re.compile(r"^bnb1[a-z0-9]{38}$")],
    "SOL": [re.compile(rf"^{B58}{{32,44}}$")],
    "XMR": [re.compile(rf"^[48]{B58}{{94}}$")],
}


def is_valid(coin: str, addr: str) -> bool:
    patterns = VALIDATORS.get(coin)
    if patterns is None:  # 목록에 없는 코인은 최소 길이만 확인
        return len(addr) >= 20
    return any(p.match(addr) for p in patterns)


# 예: "Digital Currency Address - XBT 1ABC...; alt. Digital Currency Address - ETH 0x..."
PATTERN = re.compile(r"Digital Currency Address\s*-\s*([A-Za-z0-9]+)\s+([^\s;]+)")


def download(urls: list[str]) -> str:
    last_error = None
    for url in urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.read().decode("utf-8-sig", errors="replace")
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            print(f"다운로드 실패: {url} ({exc})", file=sys.stderr)
    raise SystemExit(f"모든 주소에서 다운로드에 실패했습니다: {last_error}")


def join_remarks(sdn: str, comments: str) -> list[str]:
    """번호마다 잘린 Remarks 에 이어지는 글을 붙인다."""
    remarks = {}
    for record in csv.reader(io.StringIO(sdn)):
        if len(record) >= 12 and record[0].strip().isdigit():
            remarks[record[0].strip()] = record[-1]  # 빈칸도 그대로 — 주소 앞에서 잘렸을 수 있다
    for record in csv.reader(io.StringIO(comments)):
        if len(record) >= 2 and record[0].strip() in remarks:
            remarks[record[0].strip()] += record[1]
    return list(remarks.values())


def extract(texts: list[str]) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    seen = {}
    rejected = set()
    for remarks in texts:
        for coin, addr in PATTERN.findall(remarks):
            coin = coin.upper()
            if coin == "XBT":
                coin = "BTC"
            addr = addr.strip().rstrip(",.")
            if not is_valid(coin, addr):
                rejected.add((coin, addr))
                continue
            # EVM 주소는 대소문자만 다른 중복을 하나로 합친다
            key = (coin, addr.lower() if EVM.match(addr) else addr)
            seen.setdefault(key, (coin, addr))
    return sorted(seen.values()), sorted(rejected)


def main() -> None:
    comments = download(COMMENTS_URLS)
    if not comments.strip():
        raise SystemExit("SDN_COMMENTS.CSV 가 비었습니다. 주소가 잘린 채 저장되지 않게 멈춥니다.")
    rows, rejected = extract(join_remarks(download(SDN_URLS), comments))
    for coin, addr in rejected:
        print(f"제외(형식 불일치): {coin} {addr}", file=sys.stderr)
    if not rows:
        raise SystemExit("추출된 주소가 0건입니다. 파일 형식이 바뀌었을 수 있습니다.")
    with open(OUTPUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["currency", "address", "source"])
        for coin, addr in rows:
            writer.writerow([coin, addr, SOURCE])
    print(f"완료: {len(rows)}건 -> {OUTPUT} (형식 불일치로 제외 {len(rejected)}건)")


if __name__ == "__main__":
    main()
