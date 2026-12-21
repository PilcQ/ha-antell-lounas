-- Ajettu Supabase-projektiin sveitsi-rinteet-app (ucdpjogkfwougtswreta) 21.12.2026.
-- Puhelinsovelluksen suuntaa-antava käyttäjämäärä: satunnainen laitetunniste ja päivä. Ei IP-osoitteita.
-- Skeema private on luotu Sveitsin rinteiden laskurin yhteydessä (anon ja authenticated eivät pääse siihen).
create table if not exists private.antell_visits (
  device uuid not null,
  day date not null,
  primary key (day, device)
);
alter table private.antell_visits enable row level security;
revoke all on private.antell_visits from public, anon, authenticated;

-- Kirjaa laitteen käynnin tälle päivälle ja palauttaa 7 päivän eri laitteiden määrän.
create or replace function public.record_antell_visit(device uuid)
returns integer
language plpgsql
security definer
set search_path = ''
as $$
declare
  today date := (now() at time zone 'Europe/Helsinki')::date;
  n integer;
begin
  insert into private.antell_visits (device, day) values (record_antell_visit.device, today)
  on conflict do nothing;
  delete from private.antell_visits where day < today - 7;
  select count(distinct v.device) into n from private.antell_visits v where v.day > today - 7;
  return n;
end;
$$;

-- Pelkkä lukumäärä, ei tunnisteita.
create or replace function public.antell_weekly_users()
returns integer
language sql
stable
security definer
set search_path = ''
as $$
  select count(distinct v.device)::integer from private.antell_visits v
  where v.day > (now() at time zone 'Europe/Helsinki')::date - 7;
$$;

revoke all on function public.record_antell_visit(uuid) from public;
revoke all on function public.antell_weekly_users() from public;
grant execute on function public.record_antell_visit(uuid) to anon, authenticated;
grant execute on function public.antell_weekly_users() to anon, authenticated;
