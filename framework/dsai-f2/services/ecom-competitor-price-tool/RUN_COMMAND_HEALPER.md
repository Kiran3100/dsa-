## To start docker 
docker compose up -d

## To buidl and start docker
docker compose up --build

## To shutdown docker with remove
docker compose down

## To stop docker 
docker stop price_mysql price_adminer

## To remove container image
docker rm price_mysql price_adminer

## To Create table 
python -m shared.db.init_db

## To access mysql admin console
http://localhost:8080/?server=mysql

## To run the application services Swagger
uvicorn ingestion_service.app.api:app --reload --port 8001
uvicorn analytics_service.app.api:app --reload --port 8002

## Maintain uniqueness 
ALTER TABLE sku_master ADD UNIQUE KEY unique_sku (sku_id);

ALTER TABLE internal_price ADD UNIQUE KEY unique_price (sku_id, list_price);

ALTER TABLE competitor_price_raw ADD UNIQUE KEY unique_comp (product_name, platform, price);

ALTER TABLE ignored_sku_mapping ADD UNIQUE KEY unique_ignore (primary_sku_id, ignored_sku_id);

ALTER TABLE comparison_result ADD UNIQUE KEY unique_sku_price (sku_name,my_price);

commit;