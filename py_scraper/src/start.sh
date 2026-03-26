docker network create link-scraper-net;
docker network connect link-scraper-net mysql57;
docker network connect link-scraper-net redis-asl;
docker network connect link-scraper-net neo4j;
docker run -d \
  --name link-scraper \
  --network link-scraper-net \
  -e MYSQL_HOST=mysql57 \
  -e REDIS_HOST=redis-asl \
  -e REDIS_PORT=6379 \
  -e NEO4J_URI=bolt://neo4j:7687 \
  -e ENABLED_MODULES=allstarlink,aredn \
  -e LOG_LEVEL=INFO \
  -e RATE_LIMIT=60 \
  -e REQUEST_DELAY_MAX=1 \
  -e REQUEST_DELAY_MIN=0.8 \
  -e COOLDOWN_429=30 \
  -e MAX_RETRIES=3 \
  -e RETRY_BACKOFF=2 \
  -e TZ=Asia/Shanghai \
  link-scraper;
 