create extension if not exists pg_cron;

select cron.schedule(
  'avalon-hover-cleanup',
  '*/15 * * * *',
  'select public.delete_expired_connections()'
);
