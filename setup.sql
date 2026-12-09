create table if not exists bml_models (
  id text primary key,
  data jsonb not null,
  updated_at timestamptz default now()
);
create table if not exists bml_decisions (
  id text primary key,
  data jsonb not null,
  updated_at timestamptz default now()
);
-- Row level security on with no policies: only the service key (kept in Streamlit secrets) can read or write.
alter table bml_models enable row level security;
alter table bml_decisions enable row level security;
