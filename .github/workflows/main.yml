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


def extract(text: str) -> list[tuple[str, str]]:
    rows = set()
    for record in csv.reader(io.StringIO(text)):
        if not record:
            continue
        remarks = record[-1]  # SDN.CSV 는 Remarks 가 마지막 열
        for coin, addr in PATTERN.findall(remarks):
            coin = coin.upper()
            if coin == "XBT":
                coin = "BTC"
            rows.add((coin, addr.strip().rstrip(",.")))
    return sorted(rows)


def main() -> None:
    rows = extract(download())
    if not rows:
        raise SystemExit("추출된 주소가 0건입니다. 파일 형식이 바뀌었을 수 있습니다.")
    with open(OUTPUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["currency", "address", "source"])
        for coin, addr in rows:
            writer.writerow([coin, addr, SOURCE])
    print(f"완료: {len(rows)}건 -> {OUTPUT}")


if __name__ == "__main__":
    main()
