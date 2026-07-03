# Amazon Beauty Bestseller Tracker

이 프로젝트는 아마존 뷰티 베스트셀러 순위를 매일 자동으로 수집해 CSV 파일로 저장하는 Python 스크립트입니다.

## 설치

1. Python 3.9 이상이 필요합니다.
2. 가상환경을 만들고 활성화합니다.

```bash
python -m venv .venv
.\.venv\Scripts\activate
```

3. 필요한 패키지를 설치합니다.

```bash
pip install -r requirements.txt
```

## 사용법

```bash
python amazon_beauty_bestseller_scraper.py
```

기본 실행은 `amazon_beauty_bestsellers.csv`에 결과를 저장합니다.

### 옵션

- `--url`: 수집할 아마존 베스트셀러 페이지 URL
- `--output`: 결과 CSV 파일 경로
- `--verbose`: 디버그 로깅 활성화

예:

```bash
python amazon_beauty_bestseller_scraper.py --output data/bestsellers.csv --verbose
```

## 자동 실행 스케줄링

### Windows Task Scheduler

1. 작업 스케줄러 열기
2. 새 작업 생성
3. 트리거에서 `매일` 선택
4. 동작에서 프로그램/스크립트에 Python 실행 경로 입력
5. 인수에 `"<프로젝트 경로>\\amazon_beauty_bestseller_scraper.py"` 입력

예:

```
C:\Users\USER\OneDrive\Desktop\VS code\amazon-beauty-tracker\amazon_beauty_bestseller_scraper.py
```

### cron (Linux / WSL)

```cron
0 2 * * * /usr/bin/python3 /path/to/amazon_beauty_bestseller_scraper.py --output /path/to/amazon_beauty_bestsellers.csv
```

## 텍스트 입력 파서 툴

Amazon 베스트셀러 텍스트를 붙여넣어 CSV로 변환할 때 사용합니다.

### 예시 입력 형식

```text
[1위]
제품명
별 5개 중 4.6
 26,641
KRW 32,159
-------------------------
```

### 사용법

```bash
python amazon_bestseller_text_to_csv.py --output parsed.csv
```

stdin으로 붙여넣기:

```bash
python amazon_bestseller_text_to_csv.py --output parsed.csv
```

### 파일에서 읽기

```bash
python amazon_bestseller_text_to_csv.py --input bestseller.txt --output parsed.csv
```

## 참고

- Amazon 페이지 구조가 바뀌면 파서가 동작하지 않을 수 있습니다.
- `--url`을 사용하면 다른 국가별 아마존 페이지로도 변경할 수 있습니다.
