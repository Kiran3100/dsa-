# cd docker file path

<!-- my sql connection through bash -->
# docker exec -it mysql mysql -u root -pdebezium inventory

<!-- postgres connection through bash -->
# docker exec -it postgres psql -U postgres -d shop

<!-- mongo connection through bash -->
# docker exec -it mongo mongo -u root -pdebezium shop

<!-- kafka connection through bash -->
# docker exec -it kafka kafka-topics --bootstrap-server localhost:9092 --list
