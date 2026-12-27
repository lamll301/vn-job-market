# Hướng dẫn dự án

## Tổng quan

Ứng dụng Python thu thập tin tuyển dụng từ VietnamWorks, CareerLink và TopCV, chuẩn hóa thành các bản ghi `Job` rồi lưu vào MongoDB. Repository hiện có ba workflow CLI (crawl, re-check, backup) và giao diện desktop Tkinter/CustomTkinter.

Nên dùng Python 3.11 khi phát triển để đồng nhất với GitHub Actions. Code hiện dùng cú pháp yêu cầu Python 3.10 trở lên.

## Lệnh thường dùng

Chạy lệnh từ thư mục gốc repository bằng PowerShell:

| Tác vụ | Lệnh |
|---|---|
| Tạo virtual environment | `python -m venv .venv` |
| Kích hoạt virtual environment | `.\.venv\Scripts\Activate.ps1` |
| Cài dependencies cho máy local/dev | `python -m pip install -r requirements/dev.txt` |
| Crawl tất cả site đã cấu hình | `python cmd/crawler.py` |
| Re-check tin đã có | `python cmd/recheck.py` |
| Backup MongoDB vào máy local | `python cmd/backup.py` |
| Compile source và script lệnh | `python -m compileall -q src cmd` |

Repository chưa cấu hình test suite, test runner, linter hoặc formatter. Không có framework migration; index được tạo khi khởi tạo `JobRepository`.

`requirements.txt` tham chiếu `requirements/dev.txt`. GitHub Actions cài bộ dependency gọn hơn: `requirements/crawler.txt` cho crawl/re-check và `requirements/backup.txt` cho backup. Workflow backup cũng cài MongoDB Database Tools (`mongodump`).

## Cấu hình và bí mật

`src/config.py` dùng `python-dotenv` để đọc `.env` từ thư mục làm việc hiện tại. Các biến bắt buộc:

- `MONGODB_URI`
- `MONGODB_DATABASE`

Biến tùy chọn cho thông báo backup:

- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`

Sao chép `.env.example` thành `.env` rồi điền giá trị local. Không hardcode credentials và không commit `.env`. GitHub Actions nhận các giá trị này từ repository secrets.

Cấu hình tìm kiếm của crawler và chính sách re-check nằm trong `src/config.py`. Giữ ổn định các tên source (`vietnamworks`, `careerlink`, `topcv`) vì chúng được dùng để truy vấn và khử trùng lặp dữ liệu.

## Cấu trúc dự án

```text
.
├── cmd/                       # Entry point cho workflow local và CI
│   ├── crawler.py             # Crawl tất cả nguồn đã cấu hình
│   ├── recheck.py             # Chỉ re-check các job đã lưu
│   └── backup.py              # Dump MongoDB, nén ZIP, upload Telegram ở chế độ strict
├── requirements/              # Dependencies dùng chung và theo từng workflow
├── src/
│   ├── main.py                # Dispatcher local cũ; hiện mặc định chạy backup
│   ├── config.py              # Environment, cấu hình tìm kiếm và chính sách re-check
│   ├── core/
│   │   ├── http_client.py     # HTTP async dùng chung, retry, delay và xử lý lỗi
│   │   ├── interfaces.py      # Contract ListFetcher và DetailEnricher
│   │   ├── pipeline.py        # Pipeline producer-consumer dùng chung
│   │   ├── *_pipeline.py      # Fetcher, enricher và pipeline builder theo site
│   │   ├── recheck.py         # Chọn, so sánh và cập nhật job cần re-check
│   │   └── run.py             # Điều phối crawl và re-check
│   ├── parsers/               # Parse dữ liệu từng site và chuyển thành Job
│   ├── models/job.py          # Dataclass/schema Job dùng chung
│   ├── database/              # Kết nối MongoDB, repository và logic backup
│   ├── notifications/         # Destination gửi backup qua Telegram
│   └── ui/                    # Ứng dụng CustomTkinter, views và components
├── assets/                    # Tài nguyên giao diện
├── backups/                   # File backup local (được gitignore)
└── .github/workflows/         # Workflow CI chạy theo lịch hoặc thủ công
```

## Kiến trúc và luồng dữ liệu

- `cmd/crawler.py` gọi `core.run.run_all()`, chạy tuần tự VietnamWorks, CareerLink rồi TopCV. Cấu hình tìm kiếm từng site được đọc từ `src/config.py`.
- Mỗi site cung cấp listing fetcher và detail enricher theo interface trong `core/interfaces.py`. Logic parse riêng nằm trong `parsers/`; điều phối crawl và dedup dùng chung nằm trong `core/pipeline.py`.
- `CrawlPipeline` lọc các bản ghi đã đầy đủ theo từng trang, enrich job mới hoặc chưa đầy đủ bằng async workers, và tiếp tục khi một job riêng lẻ lỗi. Vì PyMongo là synchronous, thao tác ghi MongoDB dùng `asyncio.to_thread`.
- `cmd/recheck.py` gọi dịch vụ re-check độc lập với crawl. Mặc định dịch vụ chọn job từ 3 đến 30 ngày tuổi, re-check mỗi job tối đa một lần trong 7 ngày và bỏ qua job sắp hết hạn. Giới hạn theo nguồn được đặt tại `core/run.py`: VietnamWorks không giới hạn; CareerLink và TopCV tối đa 100 job mỗi lần chạy.
- `JobRepository` ghi vào collection `jobs`. `cmd/backup.py` dùng `mongodump`, tạo ZIP có timestamp trong `backups/` và có thể upload qua Telegram. Entry point backup trên CI yêu cầu Telegram destination đã cấu hình để file không bị mất khi runner kết thúc.
- Workflow GitHub Actions nằm trong `.github/workflows/`; mỗi workflow có thể chạy theo lịch hoặc bằng `workflow_dispatch`.

## Quy ước và bất biến quan trọng

- Theo convention Python hiện tại: module/hàm/biến dùng `snake_case`, class dùng `PascalCase`.
- Đặt logic request và parse riêng của từng site trong pipeline/parser tương ứng. Tái sử dụng `AsyncHttpClient` để giữ thống nhất HTTP async, retry và delay; không tạo client riêng cho từng request hoặc bỏ qua các kiểm soát này.
- Giữ schema job chuẩn trong `src/models/job.py`. Khóa duy nhất MongoDB là `(source, source_id)`; không đổi tên các field này, collection `jobs` hoặc giá trị source nếu chưa có phương án tương thích dữ liệu.
- Crawl cố ý không ghi đè các field do re-check quản lý (`last_rechecked_at`, `is_closed`). Re-check chỉ cập nhật field được theo dõi cùng timestamp re-check. Giữ sự phân tách này khi chỉnh persistence.
- `src/main.py` là dispatcher cũ và hiện gọi `run_backup()` khi chạy trực tiếp. Dùng các script trong `cmd/` cho workflow CLI; không mặc định `python src/main.py` sẽ mở UI hoặc chạy crawler.
- UI desktop nằm trong `src/ui/`, hỗ trợ duyệt job, crawl và backup. Đây không phải entry point mà các workflow CI sử dụng.
- Backup local cần MongoDB Database Tools có trên `PATH`. Telegram upload chỉ bật khi có cả hai biến cấu hình Telegram; backup CI chạy strict mode và báo lỗi nếu thiếu destination hoặc upload thất bại.
