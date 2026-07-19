# stock_secretary
```text
├── app/
│   ├── __init__.py          # 初始化Flask與擴充套件
│   ├── routes.py            # API路由(Controller層)
│   ├── services.py          # 核心商業邏輯(Service層)
│   ├── scrapers/            # 爬蟲模組
│   │   ├── __init__.py      # 爬蟲總機
│   │   ├── twse.py          # 台灣證券交易所抓取邏輯
│   │   └── yahoo_finance.py # Yahoo財經抓取
│   ├── models.py            # 資料庫實體模型
│   └── utils/               # 共用工具與輔助函式
│       └── logger.py        # 日誌記錄設定
├── config.py                # 全域設定檔(開發、測試、正式環境配置)
├── requirements.txt         # 專案依賴套件清單
└── run.py                   # 程式啟動進入點
```