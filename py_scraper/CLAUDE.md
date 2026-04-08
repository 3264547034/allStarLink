# CLAUDE.md

## 2026-04-08 BrandMeister Runtime Update

This section overrides older BrandMeister notes in this file when they conflict with current code.

1. BrandMeister now uses its own `brandmeister_rate_limiter`. It does not share the same limiter bucket with AllStarLink.
2. The default BrandMeister request policy matches AllStarLink pacing: `120` requests per `60` seconds, plus `0.3-0.5` second random delay before each request.
3. `BRANDMEISTER_REQUEST_TIMEOUT_SECONDS` now defaults to `300` seconds.
4. BrandMeister realtime event fetching has event-level retries. Default retry count is `3`.
5. BrandMeister logs HTTP `429` responses explicitly before cooldown and retry.
6. `brandmeister.talkgroup` now consumes the main queue concurrently with worker count from `BRANDMEISTER_MAX_PARALLEL_JOBS`.
7. `talkgroup/{id}/devices` uses a dedicated `60` second timeout. Timeout items go to the retry queue only.
8. The talkgroup retry queue is consumed by a dedicated background async worker. Single-item failures no longer abort the whole batch.
9. The old pending-batch compensation mechanism for BrandMeister has been removed.
10. `brandmeister.cluster` and `brandmeister.talkgroup` now clear stale batches before seeding the current batch, so a new batch directly overrides old pending batches instead of compensating them first.

## 2026-04-08 BrandMeister Runtime Update

This section overrides older BrandMeister notes in this file when they conflict with current code.

1. BrandMeister now uses its own `brandmeister_rate_limiter`. It does not share the same limiter bucket with AllStarLink.
2. The default BrandMeister request policy matches AllStarLink pacing: `120` requests per `60` seconds, plus `0.3-0.5` second random delay before each request.
3. `BRANDMEISTER_REQUEST_TIMEOUT_SECONDS` now defaults to `300` seconds.
4. BrandMeister realtime event fetching has event-level retries. Default retry count is `3`.
5. BrandMeister logs HTTP `429` responses explicitly before cooldown and retry.
6. `brandmeister.talkgroup` now consumes the main queue concurrently with worker count from `BRANDMEISTER_MAX_PARALLEL_JOBS`.
7. `talkgroup/{id}/devices` uses a dedicated `60` second timeout. Timeout items go to the retry queue only.
8. The talkgroup retry queue is consumed by a dedicated background async worker. Single-item failures no longer abort the whole batch.
9. The old pending-batch compensation mechanism for BrandMeister has been removed.
10. `brandmeister.cluster` and `brandmeister.talkgroup` now clear stale batches before seeding the current batch, so a new batch directly overrides old pending batches instead of compensating them first.

鏈枃浠剁敤浜庤鏄?`py_scraper` 褰撳墠婧愮爜缁撴瀯銆佹ā鍧楄亴璐ｃ€佽繍琛屾柟寮忎笌寮€鍙戠害瀹氥€?

濡傛灉鏂囨。涓?`src/link_scraper/` 瀹為檯瀹炵幇鍐茬獊锛屼互婧愮爜涓哄噯銆?

## 椤圭洰姒傝堪

`py_scraper` 鏄竴涓熀浜?Python 鐨勯摼璺暟鎹噰闆嗛」鐩紝褰撳墠閲囩敤 V3 妯″潡鍖栬繍琛屾椂鏋舵瀯锛岀粺涓€璋冨害澶氫釜鏁版嵁婧愭ā鍧楋紝灏嗛噰闆嗙粨鏋滃啓鍏ワ細

1. MySQL
2. Neo4j
3. Redis

褰撳墠宸叉帴鍏ョ殑 source module锛?

1. `allstarlink`
2. `aredn`
3. `brandmeister`

椤圭洰鐩爣锛?

1. 鍛ㄦ湡鎬ф姄鍙栧叕缃戣妭鐐瑰拰閾捐矾鏁版嵁
2. 淇濈暀 ODS 鍘熷蹇収
3. 缁存姢 DIM 鏈€鏂版€?
4. 鍦?Neo4j 涓繚瀛樿妭鐐瑰拰鍏崇郴鍥?
5. 鐢?Redis 绠＄悊鎵规銆侀槦鍒椼€佽繍琛岄攣鍜屼换鍔＄姸鎬?

## 褰撳墠婧愮爜鐩綍

```text
src/link_scraper/
鈹溾攢鈹€ app/                     # 鍚姩銆佸鍣ㄣ€佷笂涓嬫枃銆佷换鍔℃敞鍐屻€佽皟搴﹀櫒
鈹溾攢鈹€ config/                  # 鍏ㄥ眬閰嶇疆涓庣幆澧冨彉閲忓姞杞?
鈹溾攢鈹€ database/                # MySQL / Neo4j 鍩虹杩炴帴绠＄悊
鈹溾攢鈹€ modules/
鈹?  鈹溾攢鈹€ allstarlink/         # AllStarLink 妯″潡
鈹?  鈹溾攢鈹€ aredn/               # AREDN 妯″潡
鈹?  鈹斺攢鈹€ brandmeister/        # BrandMeister 妯″潡
鈹溾攢鈹€ sources/                 # source 缁勪欢宸ュ巶
鈹溾攢鈹€ task_queue/              # Redis 浼樺厛绾ч槦鍒?
鈹斺攢鈹€ utils/                   # BatchManager銆丟eoEnricher銆丷ateLimiter銆丩ogger
```

鍚勫眰鑱岃矗锛?

1. `app/` 鍙礋璐ｅ簲鐢ㄧ紪鎺掞紝涓嶆壙杞芥暟鎹簮鐗规湁閫昏緫
2. `config/` 缁熶竴鍔犺浇鐜鍙橀噺鍜岃繍琛屾椂閰嶇疆
3. `database/` 璐熻矗鍩虹瀛樺偍杩炴帴涓庢墽琛?
4. `modules/` 璐熻矗鍚勬暟鎹簮鐨?jobs / services / repositories / source / models
5. `task_queue/` 鎻愪緵 Redis 浼樺厛绾ч槦鍒楄兘鍔?
6. `utils/` 鎻愪緵璺ㄦā鍧楀叡浜殑鎵规銆侀檺娴併€佹棩蹇椼€佸湴鐞嗗寮虹瓑鑳藉姏

## 鏍稿績鏋舵瀯鍘熷垯

1. 鐢熶骇瀹炵幇鍙湅 `src/link_scraper/`
2. 姣忎釜鏁版嵁婧愭ā鍧楄嚜鍖呭惈 `jobs / schedules / services / repositories / source / models`
3. 鍏ㄥ眬灞傚彧璐熻矗閫氱敤杩愯鏃惰兘鍔涳紝涓嶆壙杞?source 鐗规湁閫昏緫
4. 浼樺厛淇濈暀 ODS 鍘熷鏁版嵁锛屽啀鎶藉彇 DIM 褰撳墠鎬?
5. 褰撳€兼湭鐭ユ椂鍐?`NULL`锛屼笉瑕佷吉閫?`0`
6. 浠诲姟璋冨害鐢?`ScheduleSpec` 鎻忚堪锛屼笟鍔′换鍔′笉鐩存帴绠＄悊鍏ㄥ眬璋冨害鍣?

## 杩愯鏃跺惎鍔ㄩ摼璺?

褰撳墠鍚姩娴佺▼锛?

1. `link_scraper.main`
   - 璇诲彇鍛戒护琛屽弬鏁?
   - 璋冪敤 `run_application(...)`

2. `app.bootstrap`
   - `configure_logging()`
   - `Settings.load()`
   - `load_modules(settings)`
   - 鍒涘缓 `AppScheduler`

3. `app.container`
   - 鍒涘缓 Redis client
   - 杩炴帴 Neo4j
   - 杩炴帴 MySQL
   - 鍒涘缓 `RedisPriorityQueue`
   - 鍒涘缓 `RateLimiter`
   - 鍒涘缓 `BatchManager`

4. `app.context`
   - 鑱氬悎鍏变韩渚濊禆鍒?`AppContext`

5. `app.task_registry`
   - 娉ㄥ唽鍚?module 鏆撮湶鐨?jobs

6. `app.scheduler`
   - 缁熶竴鎷夎捣骞惰皟搴︽墍鏈?job

褰撳墠璋冨害妯″紡锛?

1. `continuous`
   - 浠诲姟鑷韩甯搁┗杩愯
   - scheduler 璐熻矗鎷夎捣鍜屽紓甯告仮澶?

2. `interval`
   - scheduler 鎸夊浐瀹氶棿闅旀墽琛?`run_once`

3. `manual`
   - 浠呮敞鍐岋紝涓嶈嚜鍔ㄨ繍琛?

## 鍏叡杩愯鏃剁粍浠?

### `Settings.load()`

缁熶竴浠庣幆澧冨彉閲忓姞杞藉畬鏁磋繍琛岄厤缃紝瑕嗙洊锛?

1. MySQL
2. Neo4j
3. Redis
4. 缃戠粶闄愭祦
5. scheduler
6. allstarlink / aredn / brandmeister 鍚勬ā鍧楅厤缃?

### `AppContext`

褰撳墠娉ㄥ叆鐨勫叡浜緷璧栵細

1. `settings`
2. `redis_client`
3. `relational_storage_manager`
4. `graph_storage_manager`
5. `priority_queue`
6. `rate_limiter`
7. `batch_manager`

### `BatchManager`

鑱岃矗锛?

1. 鐢熸垚鍜屽鐢ㄥ皬鏃剁骇 `batch_no`
2. 璁╁涓ā鍧楀叡浜悓涓€灏忔椂鎵规

### `RelationalStorageManager`

鑱岃矗锛?

1. 绠＄悊 MySQL 杩炴帴
2. 鎵ц鏌ヨ銆佸啓鍏ュ拰浜嬪姟

娉ㄦ剰锛?

1. `initialize()` 褰撳墠涓嶄細鑷姩寤鸿〃
2. 榛樿鍋囪 MySQL 琛ㄧ粨鏋勫凡瀛樺湪
3. 鍒濆鍖栬〃缁撴瀯闇€瑕佹墜宸ユ墽琛?`resource/database/init.sql`

### `GraphStorageManager`

璐熻矗 Neo4j 杩炴帴涓庡浘鍐欏叆銆?

### `RedisPriorityQueue`

褰撳墠涓昏鏈嶅姟浜?AllStarLink 娣辨姄閾捐矾锛岀敤浜庡緟鎶撹妭鐐圭殑浼樺厛绾ц皟搴︺€?

## Source Modules

### AllStarLink

鐩綍锛?

```text
src/link_scraper/modules/allstarlink/
鈹溾攢鈹€ jobs/
鈹溾攢鈹€ schedules/
鈹溾攢鈹€ services/
鈹溾攢鈹€ repositories/
鈹溾攢鈹€ source/
鈹溾攢鈹€ models/
鈹斺攢鈹€ module.py
```

鑱岃矗锛?

1. 鎶撳彇鍦ㄧ嚎鑺傜偣鍒楄〃
2. 鎶撳彇鍦ㄧ嚎鑺傜偣鏁伴噺
3. 鎵弿鑺傜偣鎷撴墤
4. 娣辨姄鑺傜偣璇︽儏
5. 鍚屾 MySQL / Neo4j

褰撳墠浠诲姟閾捐矾锛?

1. `allstarlink.node_topology`
   - 涓荤敓浜ч摼璺?
   - 鎵弿鍦ㄧ嚎鑺傜偣
   - 鏇存柊 `dim_nodes`
   - 灏嗗緟娣辨姄鑺傜偣鏀惧叆 Redis 浼樺厛绾ч槦鍒?
   - worker 鎶撹鎯呭苟鍚屾 MySQL / Neo4j

2. `allstarlink.node_list_snapshot`
   - 姣忓皬鏃舵暣鐐规姄鍦ㄧ嚎鍒楄〃蹇収
   - 鍐欏叆鍒楄〃鎽樿涓庡揩鐓ф暟鎹?

3. `allstarlink.node_online_count`
   - 姣忓皬鏃舵暣鐐规姄褰撳墠鍦ㄧ嚎鏁伴噺

淇敼绾﹀畾锛?

1. API 鍙樺寲鏀?`modules/allstarlink/source/client.py`
2. 瑙ｆ瀽鍙樺寲鏀?`modules/allstarlink/source/parser.py`
3. 棰嗗煙鏄犲皠鏀?`modules/allstarlink/source/mapper.py`
4. 鎸佷箙鍖栨敼 `repositories/` 涓?`models/record/`
5. 涓氬姟閾捐矾鏀?`services/`

### AREDN

鐩綍锛?

```text
src/link_scraper/modules/aredn/
鈹溾攢鈹€ jobs/
鈹溾攢鈹€ schedules/
鈹溾攢鈹€ services/
鈹溾攢鈹€ repositories/
鈹溾攢鈹€ source/
鈹溾攢鈹€ models/
鈹溾攢鈹€ mappers/
鈹溾攢鈹€ utils/
鈹斺攢鈹€ module.py
```

鑱岃矗锛?

1. 鎶撳彇 `https://worldmap.arednmesh.org/data/out.json`
2. 瑙ｆ瀽 worldmap payload
3. 鏄犲皠涓?`ArednNodeSnapshot`
4. 鍋氬湴鐞嗗寮?
5. 鍐欏叆 ODS銆丏IM 鍜?Neo4j
6. 閫氳繃 Redis 杩愯閿佹敮鎸佹仮澶嶅拰閲嶈窇

褰撳墠浠诲姟閾捐矾锛?

1. `aredn.online_snapshot`
   - 鎶撳彇鍦ㄧ嚎 worldmap 鏁版嵁
   - 鍐欏叆 `ods_aredn_node_online_count`
   - 杩藉姞鍐欏叆 `ods_aredn_node_online_details`
   - upsert 鍐欏叆 `dim_aredn_nodes_detail`
   - 鍚屾 Neo4j 鑺傜偣鍜?`CONNECTED_TO` 鍏崇郴
   - 浣跨敤 Redis 杩愯閿佷笌鐘舵€侀敭鎺у埗鎭㈠鍜岄噸璺?

AREDN 褰撳墠 Redis 閿細

1. `aredn:online_snapshot:run_lock`
2. `aredn:online_snapshot:state`
3. `aredn:online_snapshot:current_batch`
4. `aredn:online_snapshot:last_success_batch`
5. `aredn:online_snapshot:last_failed_batch`

淇敼绾﹀畾锛?

1. worldmap 鎶撳彇涓庨噸璇曟敼 `modules/aredn/source/client.py`
2. payload 瑙ｆ瀽鏀?`modules/aredn/source/parser.py`
3. domain 鏄犲皠鏀?`modules/aredn/source/mapper.py`
4. DIM/ODS 瀛楁鎶藉彇鏀?`modules/aredn/mappers/__init__.py`
5. MySQL / Neo4j 钀藉簱鏀?`modules/aredn/repositories/online_snapshot_repository.py`
6. 浠诲姟閾捐矾鏀?`modules/aredn/services/online_snapshot_service.py`
7. 鏁寸偣璋冨害涓庢仮澶嶉€昏緫鏀?`modules/aredn/jobs/online_snapshot_job.py`

### BrandMeister

鐩綍锛?

```text
src/link_scraper/modules/brandmeister/
鈹溾攢鈹€ jobs/
鈹溾攢鈹€ schedules/
鈹溾攢鈹€ services/
鈹溾攢鈹€ repositories/
鈹溾攢鈹€ source/
鈹溾攢鈹€ models/
鈹溾攢鈹€ utils/
鈹斺攢鈹€ module.py
```

鑱岃矗锛?

1. 鎶撳彇 master銆乨evice銆乧luster銆乼alkgroup 鏁版嵁
2. 淇濈暀姣忓皬鏃跺叏閲忓揩鐓?
3. 缁存姢 DIM 鏈€鏂版€?
4. 浣跨敤 Redis 杩愯閿佹帶鍒跺綋鍓嶅皬鏃舵壒娆＄姸鎬?

褰撳墠浠诲姟閾捐矾锛?

1. `brandmeister.device_master`
   - 鎶撳彇 master 涓庝笁绫昏澶囨暟鎹?
   - 鍐欏叆 ODS / DIM

2. `brandmeister.cluster`
   - 鎶撳彇 cluster 鏁版嵁
   - 鍐欏叆 ODS / DIM

3. `brandmeister.talkgroup`
   - 鎶撳彇 talkgroup 鏁版嵁
   - 鍐欏叆 ODS / DIM

BrandMeister 浠诲姟鍏辨€э細

1. 浣跨敤 `BrandMeisterBaseJob`
2. 褰撳墠灏忔椂鎵规鎴愬姛鍚庣瓑寰呬笅涓€灏忔椂
3. 鑻ュ綋鍓嶆壒娆＄姸鎬佷笉鏄?`SUCCESS`锛屽垯缁х画鏈皬鏃舵墽琛?
4. 閫氳繃 Redis 閿侀伩鍏嶅苟鍙戦噸澶嶆墽琛?

## 褰撳墠鏁版嵁瀛樺偍

### MySQL

宸叉槑纭娇鐢ㄧ殑鏍稿績琛ㄥ寘鎷細

1. AllStarLink
   - `dim_nodes`
   - `ods_nodes_details`
   - `ods_asl_node_online_count`
   - `ods_asl_node_online_list`
   - `ods_asl_nodes_snapshot`

2. AREDN
   - `ods_aredn_node_online_count`
   - `ods_aredn_node_online_details`
   - `dim_aredn_nodes_detail`

3. BrandMeister
   - `dim_bm_master`
   - `dim_bm_device`
   - `dim_bm_cluster`
   - `dim_bm_talkgroup`
   - `ods_bm_master_all_1h`
   - `ods_bm_device_all_1h`
   - `ods_bm_device_online_count_all_1h`
   - `ods_bm_cluster_all_1h`
   - `ods_bm_talkgroup_all_1h`

AREDN 褰撳墠钀藉簱绛栫暐锛?

1. `ods_aredn_node_online_count` 鎻掑叆鍦ㄧ嚎鏁伴噺
2. `ods_aredn_node_online_details` 杩藉姞淇濆瓨鎵规鍘嗗彶
3. `dim_aredn_nodes_detail` 淇濆瓨鑺傜偣鏈€鏂版€?
4. `ods + dim` 鍦ㄥ悓涓€涓?MySQL 浜嬪姟涓畬鎴?

BrandMeister 褰撳墠钀藉簱绛栫暐锛?

1. ODS 璁板綍姣忓皬鏃跺叏閲忓揩鐓?
2. DIM 淇濈暀鏈€鏂版€?
3. 鎸変换鍔＄矑搴﹀垎鍒淮鎶?master / device / cluster / talkgroup

### Neo4j

褰撳墠绾﹀畾锛?

1. 鑺傜偣鏍囩閫氬父浣跨敤 `Node`
2. 鍏崇郴鏍囩閫氬父浣跨敤 `CONNECTED_TO`
3. 鍥炬寜鎵规闅旂锛屼笉鍋氱畝鍗曟粴鍔ㄨ鐩?
4. AllStarLink 鑺傜偣 `unique_id = {node_id}_{batch_no}`
5. AREDN 鑺傜偣 `unique_id = {name}_{batch_no}`

### Redis

褰撳墠涓昏鐢ㄩ€旓細

1. AllStarLink 浼樺厛绾ч槦鍒?
2. 灏忔椂绾ф壒娆℃敞鍐岃〃 `batch:hour:<YYYYMMDDHH>`
3. AREDN 杩愯閿佷笌鐘舵€侀敭
4. BrandMeister 浠诲姟閿佷笌鐘舵€侀敭

## 鍚姩鏂瑰紡

瀹夎渚濊禆锛?

```bash
pip install -r requirements_neo4j.txt
```

鍚姩鍓嶅垵濮嬪寲锛?

1. 鍑嗗 MySQL / Neo4j / Redis
2. 鍦?MySQL 涓垱寤烘暟鎹簱
3. 鎵嬪伐鎵ц `resource/database/init.sql`

杩愯椤圭洰锛?

```bash
cd src
python -m link_scraper.main [rate_limit] [delay_max] [delay_min] [cooldown]
```

鍙傛暟鍧囧彲閫夛紝榛樿浠庣幆澧冨彉閲忚鍙栥€?

## 鍏抽敭鐜鍙橀噺

缃戠粶涓庨檺娴侊細

1. `RATE_LIMIT`
2. `RATE_LIMIT_WINDOW`
3. `MAX_RETRIES`
4. `RETRY_BACKOFF`
5. `REQUEST_DELAY_MIN`
6. `REQUEST_DELAY_MAX`
7. `REQUEST_TIMEOUT_SECONDS`
8. `COOLDOWN_429`

璋冨害鍣細

1. `SCHEDULER_SHUTDOWN_TIMEOUT_SECONDS`
2. `SCHEDULER_MAX_TOTAL_JOBS`
3. `ENABLED_MODULES`

鏁版嵁搴擄細

1. `MYSQL_HOST`
2. `MYSQL_USER`
3. `MYSQL_PASSWORD`
4. `MYSQL_DATABASE`
5. `MYSQL_CHARSET`
6. `NEO4J_URI`
7. `NEO4J_USER`
8. `NEO4J_PASSWORD`
9. `REDIS_HOST`
10. `REDIS_PORT`
11. `REDIS_PASSWORD`
12. `REDIS_DB`

AllStarLink 鐩稿叧锛?

1. `ALLSTARLINK_ENABLED`
2. `ALLSTARLINK_MAX_PARALLEL_JOBS`
3. `ALLSTARLINK_NODE_TOPOLOGY_ENABLED`
4. `ALLSTARLINK_NODE_TOPOLOGY_MODE`
5. `ALLSTARLINK_NODE_TOPOLOGY_TIMEOUT_SECONDS`
6. `ALLSTARLINK_NODE_TOPOLOGY_COOLDOWN_SECONDS`
7. `ALLSTARLINK_NODE_TOPOLOGY_MAX_CONSECUTIVE_FAILURES`
8. `ALLSTARLINK_NODE_LIST_SNAPSHOT_ENABLED`
9. `ALLSTARLINK_NODE_LIST_SNAPSHOT_MODE`
10. `ALLSTARLINK_NODE_LIST_SNAPSHOT_TIMEOUT_SECONDS`
11. `ALLSTARLINK_NODE_LIST_SNAPSHOT_COOLDOWN_SECONDS`
12. `ALLSTARLINK_NODE_LIST_SNAPSHOT_MAX_CONSECUTIVE_FAILURES`
13. `ALLSTARLINK_NODE_ONLINE_COUNT_ENABLED`
14. `ALLSTARLINK_NODE_ONLINE_COUNT_MODE`
15. `ALLSTARLINK_NODE_ONLINE_COUNT_TIMEOUT_SECONDS`
16. `ALLSTARLINK_NODE_ONLINE_COUNT_COOLDOWN_SECONDS`
17. `ALLSTARLINK_NODE_ONLINE_COUNT_MAX_CONSECUTIVE_FAILURES`

AREDN 鐩稿叧锛?

1. `AREDN_ENABLED`
2. `AREDN_MAX_PARALLEL_JOBS`
3. `AREDN_ONLINE_JSON_URL`
4. `AREDN_REQUEST_TIMEOUT_SECONDS`
5. `AREDN_ONLINE_SNAPSHOT_ENABLED`
6. `AREDN_ONLINE_SNAPSHOT_MODE`
7. `AREDN_ONLINE_SNAPSHOT_INTERVAL_SECONDS`
8. `AREDN_ONLINE_SNAPSHOT_TIMEOUT_SECONDS`
9. `AREDN_ONLINE_SNAPSHOT_COOLDOWN_SECONDS`
10. `AREDN_ONLINE_SNAPSHOT_MAX_CONSECUTIVE_FAILURES`

BrandMeister 鐩稿叧锛?

1. `BRANDMEISTER_ENABLED`
2. `BRANDMEISTER_MAX_PARALLEL_JOBS`
3. `BRANDMEISTER_REALTIME_URL`
4. `BRANDMEISTER_API_BASE_URL`
5. `BRANDMEISTER_REQUEST_TIMEOUT_SECONDS`
6. `BRANDMEISTER_TALKGROUP_BATCH_SIZE`
7. `BRANDMEISTER_DEVICE_MASTER_ENABLED`
8. `BRANDMEISTER_DEVICE_MASTER_MODE`
9. `BRANDMEISTER_DEVICE_MASTER_INTERVAL_SECONDS`
10. `BRANDMEISTER_DEVICE_MASTER_TIMEOUT_SECONDS`
11. `BRANDMEISTER_DEVICE_MASTER_COOLDOWN_SECONDS`
12. `BRANDMEISTER_DEVICE_MASTER_MAX_CONSECUTIVE_FAILURES`
13. `BRANDMEISTER_CLUSTER_ENABLED`
14. `BRANDMEISTER_CLUSTER_MODE`
15. `BRANDMEISTER_CLUSTER_INTERVAL_SECONDS`
16. `BRANDMEISTER_CLUSTER_TIMEOUT_SECONDS`
17. `BRANDMEISTER_CLUSTER_COOLDOWN_SECONDS`
18. `BRANDMEISTER_CLUSTER_MAX_CONSECUTIVE_FAILURES`
19. `BRANDMEISTER_TALKGROUP_ENABLED`
20. `BRANDMEISTER_TALKGROUP_MODE`
21. `BRANDMEISTER_TALKGROUP_INTERVAL_SECONDS`
22. `BRANDMEISTER_TALKGROUP_TIMEOUT_SECONDS`
23. `BRANDMEISTER_TALKGROUP_COOLDOWN_SECONDS`
24. `BRANDMEISTER_TALKGROUP_MAX_CONSECUTIVE_FAILURES`

## 娴嬭瘯

杩愯鎵€鏈夋祴璇曪細

```bash
python -m unittest discover -s tests
```

杩愯鍗曚釜娴嬭瘯鏂囦欢锛?

```bash
python -m unittest tests.test_aredn_client
```

杩愯鎸囧畾娴嬭瘯锛?

```bash
python -m unittest tests.test_v3_modules tests.test_services tests.test_snapshot_scanner
```

娴嬭瘯瑕嗙洊褰撳墠鑷冲皯鍖呮嫭锛?

1. client
2. mapper
3. repository
4. service
5. job
6. scanner
7. manager

鏂板娴嬭瘯鏃讹細

1. 鏀惧湪 `tests/`
2. 鍛藉悕閬靛惊 `test_{component}_{behavior}.py`
3. 澶栭儴渚濊禆涓€寰?mock

## 寮€鍙戠害瀹?

淇敼 source module 鏃朵紭鍏堜繚鎸佷互涓嬮摼璺竻鏅帮細

1. `source/client.py` 鎶撳師濮嬪搷搴?
2. `source/parser.py` 杞?payload
3. `source/mapper.py` 杞?domain
4. `mappers/` 鎴?`models/record/` 杞?record
5. `repositories/` 鍐欏叆鏁版嵁搴?
6. `services/` 缂栨帓涓氬姟娴佺▼
7. `jobs/` 绠＄悊浠诲姟鎵ц鏂瑰紡

鎻愪氦瀹炵幇鏃朵紭鍏堟鏌ワ細

1. 鏄惁鐮村潖灏忔椂绾?`batch_no` 鍏变韩绾﹀畾
2. 鏄惁鐮村潖 ODS 涓?DIM 鐨勮亴璐ｈ竟鐣?
3. 鏄惁鍦ㄥ€兼湭鐭ユ椂閿欒鍐欏叆榛樿 `0`
4. 鏄惁寮曞叆璺ㄥ瓨鍌ㄥ垎甯冨紡浜嬪姟鍋囪
5. 鏄惁鎶?source 鐗规湁閫昏緫娉勬紡鍒?`app/` 鎴?`config/`

## 鏁呴殰鎺掓煡

杩炴帴澶辫触鏃朵紭鍏堟鏌ワ細

1. MySQL / Neo4j / Redis 鏄惁鍙繛
2. 鐜鍙橀噺鏄惁瀹屾暣
3. 鐩爣绔彛鍜岄槻鐏
4. MySQL 琛ㄧ粨鏋勬槸鍚﹀凡鍒濆鍖?

閬囧埌闄愭祦鏃讹細

1. 璋冧綆 `RATE_LIMIT`
2. 澧炲ぇ `REQUEST_DELAY_MIN / REQUEST_DELAY_MAX`
3. 澧炲ぇ `COOLDOWN_429`

鎵规寮傚父鏃讹細

1. 妫€鏌ョ郴缁熸椂闂?
2. 妫€鏌?Redis 涓殑 `batch:hour:<YYYYMMDDHH>`
3. 妫€鏌ュ悇妯″潡鐨勭姸鎬侀敭鍜屾棩蹇?

璋冭瘯鏃ュ織鏃跺彲璁剧疆锛?

```bash
LOG_LEVEL=DEBUG
```

閲嶇偣鏃ュ織妯″潡锛?

1. `link_scraper.modules.allstarlink.source.client`
2. `link_scraper.modules.aredn.source.client`
3. `link_scraper.modules.brandmeister.source.rest_client`
4. `link_scraper.app.scheduler`
5. `link_scraper.task_queue`

## 閲嶈璇存槑

1. 鎵€鏈夋ā鍧楀叡浜皬鏃剁骇 `batch_no`
2. Neo4j 閲囩敤鎸夋壒娆′繚鐣欏巻鍙插揩鐓х殑璁捐
3. AREDN 鍚姩鎭㈠鏃讹紝鑻ュ彂鐜版棫 `running/failed` 鐘舵€侊紝浼氫紭鍏堟竻鐞?stale lock 鍚庨噸璺?
4. BrandMeister 褰撳墠鎸変换鍔＄淮搴︾淮鎶よ繍琛岄攣涓庣姸鎬?
5. MySQL 涓?Neo4j 涓嶅仛璺ㄥ瓨鍌ㄥ垎甯冨紡浜嬪姟
6. 涓嶈渚濊禆鏃у疄鐜版垨浠撳簱澶栧巻鍙茶剼鏈寚瀵兼柊寮€鍙?



## 开发流程规范

1. **先评审方案，再落地代码**：任何代码变更（包括 bug fix、功能新增、重构）均须先给出实现方案说明，经确认后再动手修改代码。方案说明应包含：改动范围、影响链路、关键决策点。
2. **关键落地点须添加中文日志**：代码实现的关键节点（如任务启动/结束、数据写入、状态变更、异常捕获、重试触发等）必须添加中文 `logger` 日志，便于运行时排查问题。
