-- Mi Librería — schema inicial (épica #29, issue #33)
-- Ref: docs/supabase/modelo-datos.md

create table public.tracks (
  id uuid primary key,
  titulo text not null default 'Sin título',
  estilo text not null default '',
  letra text not null default '',
  descripcion text not null default '',
  duracion_seg numeric not null default 0,
  creado timestamptz,
  actualizado timestamptz,
  modelo text not null default '',
  version_modelo text not null default '',
  autor text not null default '',
  usuario text not null default '',
  url_suno text not null default '',
  portada text not null default '',
  estado text not null default '',
  error text not null default '',
  instrumental boolean not null default false,
  me_gusta_catalogo boolean not null default false,
  reproducciones integer not null default 0,
  publica boolean not null default false,
  audio_storage_path text not null default '',
  inserted_at timestamptz not null default now()
);

create index tracks_creado_idx on public.tracks (creado desc nulls last);
create index tracks_estado_idx on public.tracks (estado);

create table public.sync_meta (
  id text primary key default 'default',
  ultima_sync timestamptz,
  nuevos text[] not null default '{}',
  conocidos text[] not null default '{}'
);

insert into public.sync_meta (id) values ('default')
on conflict (id) do nothing;

create table public.karaoke_timings (
  track_id uuid primary key references public.tracks (id) on delete cascade,
  lead numeric not null default 0,
  method text not null default '',
  starts jsonb not null default '[]'::jsonb,
  ends jsonb not null default '[]'::jsonb,
  modelo text not null default '',
  actualizado timestamptz default now()
);

-- Row level security (lectura pública; escritura solo service_role en sync)
alter table public.tracks enable row level security;
alter table public.sync_meta enable row level security;
alter table public.karaoke_timings enable row level security;

create policy tracks_select_anon on public.tracks
  for select to anon
  using (estado is distinct from 'error');

create policy sync_meta_select_anon on public.sync_meta
  for select to anon
  using (true);

create policy karaoke_timings_select_anon on public.karaoke_timings
  for select to anon
  using (true);

grant select on public.tracks to anon;
grant select on public.sync_meta to anon;
grant select on public.karaoke_timings to anon;

-- Storage: audio público en lectura
insert into storage.buckets (id, name, public, file_size_limit)
values ('audio', 'audio', true, 524288000)
on conflict (id) do update
set public = excluded.public;

create policy audio_objects_public_read on storage.objects
  for select to anon
  using (bucket_id = 'audio');