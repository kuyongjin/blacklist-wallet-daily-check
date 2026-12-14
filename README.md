# ofac-
opensanction/ofac  블랙지갑 데일리 추출 csv파일 

## opensanctions_addresses.csv 칸
| 칸 | 뜻 |
|---|---|
| 코인명(OpenSanctions) | 코인 이름 + `(OS제재지갑)` |
| 지갑주소 | 제재 지갑 주소 |
| 메모태그 | 거래소 공용 입금 주소(XRP · XLM · BNB · IOST 등)의 메모(데스티네이션) 태그. **비어 있으면 주소 전체가 제재 대상, 값이 있으면 그 주소의 해당 태그만 제재 대상**이다 — 주소만으로 비교하면 그 거래소의 모든 고객이 걸린다 |

맨 끝 줄 `# Last Update: …` 는 갱신 시각이다(주소 아님).
