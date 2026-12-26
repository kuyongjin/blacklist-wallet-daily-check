# OFAC SDN 암호화폐 지갑 주소 일일 추출

미국 재무부 OFAC의 SDN(Specially Designated Nationals) 목록에서 디지털 통화 지갑 주소를 추출해 CSV로 저장합니다.
GitHub Actions가 매일 실행하고, 목록이 바뀐 날만 커밋합니다.

- 출력: `ofac_sdn_crypto_addresses.csv` (`currency, address, source`)
- 데이터 출처: U.S. Department of the Treasury, Office of Foreign Assets Control (OFAC) SDN List
- 설명(Remarks)이 길어 `SDN.CSV` 에서 잘린 부분은 `SDN_COMMENTS.CSV` 를 이어 붙여 읽습니다.
- 실행: `python generate_ofac.py`
- 참고용입니다. 실제 제재 스크리닝에는 OFAC 공식 목록을 직접 확인하세요.
