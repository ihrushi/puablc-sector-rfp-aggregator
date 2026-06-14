-- Run as an Autonomous Database ADMIN-level user if a true separate schema is required.
-- Do not store the real password in source control.

create user RFP_SCANNER identified by "<replace_with_strong_password>"
  default tablespace DATA
  temporary tablespace TEMP
  quota unlimited on DATA;

grant create session to RFP_SCANNER;
grant create table to RFP_SCANNER;
grant create view to RFP_SCANNER;
grant create sequence to RFP_SCANNER;
grant create procedure to RFP_SCANNER;
grant create trigger to RFP_SCANNER;

-- Optional after workspace creation:
-- begin
--   apex_instance_admin.add_workspace(
--     p_workspace_id => null,
--     p_workspace => 'RFP_SCANNER',
--     p_primary_schema => 'RFP_SCANNER'
--   );
-- end;
-- /
