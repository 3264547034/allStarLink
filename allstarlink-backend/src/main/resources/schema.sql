create table if not exists datasource_sync_summary (
    source varchar(32) primary key,
    sync_status varchar(32) not null,
    last_sync_time timestamp null,
    total_nodes bigint not null default 0,
    online_nodes bigint not null default 0,
    message varchar(255)
);

create table if not exists node_record (
    node_id bigint auto_increment primary key,
    source varchar(32) not null,
    source_node_id varchar(128) not null,
    name varchar(255),
    callsign varchar(128),
    country varchar(64),
    city varchar(128),
    latitude decimal(10, 6),
    longitude decimal(10, 6),
    has_valid_location boolean not null default false,
    online_status varchar(16) not null,
    last_seen timestamp null,
    update_time timestamp not null,
    source_payload_ref varchar(255),
    source_attributes_json clob,
    constraint uk_node_source unique (source, source_node_id)
);

create index if not exists idx_node_record_source on node_record(source);
create index if not exists idx_node_record_online_status on node_record(online_status);
create index if not exists idx_node_record_country_city on node_record(country, city);
create index if not exists idx_node_record_location on node_record(has_valid_location, latitude, longitude);
