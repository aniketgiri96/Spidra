from prometheus_client import Counter, Histogram, Gauge, Info

scrape_requests_total = Counter(
    "spidra_scrape_requests_total", "Total scrape requests", ["strategy", "status"],
)

scrape_duration_seconds = Histogram(
    "spidra_scrape_duration_seconds", "Time spent scraping a URL", ["strategy"],
    buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0, 60.0],
)

crawl_jobs_total = Counter("spidra_crawl_jobs_total", "Total crawl jobs", ["status"])
crawl_pages_total = Counter("spidra_crawl_pages_total", "Total pages crawled")
crawl_queue_depth = Gauge("spidra_crawl_queue_depth", "Current crawl queue depth")

bot_detection_total = Counter("spidra_bot_detection_total", "Total bot detection events", ["type"])

proxy_health = Gauge("spidra_proxy_health", "Proxy health status", ["proxy"])
proxy_success_rate = Gauge("spidra_proxy_success_rate", "Proxy success rate", ["proxy"])

extraction_requests_total = Counter(
    "spidra_extraction_requests_total", "Total LLM extraction requests", ["status"],
)
extraction_duration_seconds = Histogram(
    "spidra_extraction_duration_seconds", "Time spent on LLM extraction",
    buckets=[0.5, 1.0, 2.0, 5.0, 10.0, 30.0],
)

credits_used_total = Counter("spidra_credits_used_total", "Total credits consumed", ["endpoint"])

app_info = Info("spidra", "Spidra application info")
app_info.info({"version": "1.0.0", "name": "Spidra"})
