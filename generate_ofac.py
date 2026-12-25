"""OFAC SDN 목록에서 디지털 통화(암호화폐) 지갑 주소를 추출해 CSV로 저장한다.

데이터 출처: U.S. Department of the Treasury, OFAC SDN List (공개 정부 자료)
SDN.CSV 의 마지막 열(Remarks)에 "Digital Currency Address - <코인> <주소>" 형태로 기재된다.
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


def download() -> str:
    last_error = None
    for url in SDN_URLS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.read().decode("utf-8-sig", errors="replace")
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            print(f"다운로드 실패: {url} ({exc})", file=sys.stderr)
    raise SystemExit(f"모든 주소에서 다운로드에 실패했습니다: {last_error}")


def extract(text: str) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    seen = {}
    rejected = set()
    for record in csv.reader(io.StringIO(text)):
        if not record:
            continue
        remarks = record[-1]  # SDN.CSV 는 Remarks 가 마지막 열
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
    rows, rejected = extract(download())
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
