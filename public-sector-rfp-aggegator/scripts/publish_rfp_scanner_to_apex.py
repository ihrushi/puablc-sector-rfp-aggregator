#!/usr/bin/env python3
"""Publish the current RFP scanner HTML as a public APEX application."""

from __future__ import annotations

import argparse
import getpass
import os
from pathlib import Path
from typing import Any


DEFAULT_APEX_BASE_URL = os.environ.get(
    "APEX_BASE_URL",
    "https://replace-with-apex-ords-base-url/ords",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wallet-dir", required=True)
    parser.add_argument("--dsn", required=True)
    parser.add_argument("--user", required=True)
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--apex-base-url", default=DEFAULT_APEX_BASE_URL)
    parser.add_argument("--app-id", type=int, default=110)
    parser.add_argument("--app-alias", default="FY27-APAC-RFP-SCANNER")
    parser.add_argument("--app-name", default="FY27 APAC Public Sector Infra & PaaS Cloud RFP Scanner")
    parser.add_argument("--page-id", type=int, default=1)
    parser.add_argument("--page-alias", default="HOME")
    parser.add_argument("--html-file", type=Path, default=Path("apac-public-sector-cloud-rfp-june-2026.html"))
    parser.add_argument("--data-json", type=Path, default=Path("reports/rfp_scanner_data.json"))
    parser.add_argument("--password-env", default="OCI_DB_PASSWORD")
    parser.add_argument("--password-prompt", action="store_true")
    parser.add_argument("--wallet-password-env", default="OCI_DB_WALLET_PASSWORD")
    parser.add_argument("--wallet-password-same-as-db", action="store_true")
    return parser.parse_args()


def read_password(args: argparse.Namespace) -> str:
    password = os.environ.get(args.password_env)
    if password:
        return password
    if args.password_prompt:
        return getpass.getpass("Oracle DB password: ")
    raise ValueError(f"Missing database password in {args.password_env}")


def connect(args: argparse.Namespace) -> Any:
    import oracledb

    wallet_dir = str(Path(args.wallet_dir).expanduser())
    password = read_password(args)
    os.environ["TNS_ADMIN"] = wallet_dir
    connect_args: dict[str, Any] = {
        "user": args.user,
        "password": password,
        "dsn": args.dsn,
        "config_dir": wallet_dir,
        "wallet_location": wallet_dir,
    }
    wallet_password = os.environ.get(args.wallet_password_env)
    if wallet_password:
        connect_args["wallet_password"] = wallet_password
    elif args.wallet_password_same_as_db:
        connect_args["wallet_password"] = password
    return oracledb.connect(**connect_args)


def read_bytes(path: Path) -> bytes:
    if not path.exists():
        raise FileNotFoundError(path)
    return path.read_bytes()


def publish(
    connection: Any,
    args: argparse.Namespace,
    html_bytes: bytes,
    json_bytes: bytes,
    auth_id: int,
    ui_id: int,
    theme_component_id: int,
    theme_number: int,
    page_template_id: int,
) -> None:
    cursor = connection.cursor()
    iframe_src = f"files/static/v1/{args.html_file.name}"
    json_file_name = args.data_json.name
    cursor.execute(
        """
        declare
          l_workspace_id number;
        begin
          l_workspace_id := apex_util.find_security_group_id(p_workspace => :workspace);
          apex_util.set_security_group_id(l_workspace_id);

          wwv_flow_imp.import_begin(
            p_version_yyyy_mm_dd => '2024.10.31',
            p_release => '24.2.16',
            p_default_workspace_id => l_workspace_id,
            p_default_application_id => :app_id,
            p_default_owner => :owner
          );

          begin
            wwv_flow_imp.remove_application(
              p_application_id => :app_id,
              p_workspace_id => l_workspace_id,
              p_delete_feedback => true
            );
          exception
            when others then
              null;
          end;

          wwv_flow_imp.create_flow(
            p_id => :app_id,
            p_security_group_id => l_workspace_id,
            p_display_id => :app_id,
            p_owner => :owner,
            p_name => :app_name,
            p_alias => :app_alias,
            p_home_link => 'f?p=' || :app_id || ':1',
            p_page_view_logging => 'YES',
            p_flow_language => 'en',
            p_flow_language_derived_from => 'FLOW_PRIMARY_LANGUAGE',
            p_flow_image_prefix => '/i/',
            p_media_type => 'text/html',
            p_public_user => 'APEX_PUBLIC_USER',
            p_logo_type => 'T',
            p_logo_text => :app_name,
            p_default_page_template => :page_template_id,
            p_theme_id => :theme_number,
            p_flow_version => '1.0',
            p_flow_status => 'AVAILABLE',
            p_build_status => 'RUN_AND_BUILD',
            p_exact_substitutions_only => 'Y',
            p_browser_cache => 'N',
            p_browser_frame => 'A',
            p_referrer_policy => 'strict-origin',
            p_deep_linking => 'Y',
            p_authentication => 'PLUGIN',
            p_authentication_id => :auth_id,
            p_authorize_public_pages_yn => 'Y'
          );

          wwv_flow_imp.create_authentication(
            p_id => :auth_id,
            p_flow_id => :app_id,
            p_name => 'No Authentication',
            p_scheme_type => 'NATIVE_DAD'
          );

          wwv_flow_imp_shared.create_template(
            p_id => :page_template_id,
            p_flow_id => :app_id,
            p_name => 'Bare Page',
            p_internal_name => 'BARE_PAGE',
            p_theme_id => :theme_number,
            p_header_template => '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>#TITLE#</title>#HEAD#</head><body>#FORM_OPEN#',
            p_footer_template => '#FORM_CLOSE#</body></html>',
            p_error_page_template => '<main><h1>#MESSAGE#</h1><pre>#ADDITIONAL_INFO#</pre></main>'
          );

          wwv_flow_imp_shared.create_theme(
            p_id => :theme_component_id,
            p_flow_id => :app_id,
            p_theme_id => :theme_number,
            p_theme_name => 'Oracle Minimal',
            p_theme_internal_name => 'ORACLE_MINIMAL',
            p_ui_type_name => 'DESKTOP',
            p_is_locked => false,
            p_default_page_template => :page_template_id,
            p_error_template => :page_template_id,
            p_printer_friendly_template => :page_template_id,
            p_login_template => :page_template_id
          );

          wwv_flow_imp_shared.create_user_interface(
            p_id => :ui_id,
            p_flow_id => :app_id,
            p_ui_type_name => 'DESKTOP',
            p_display_name => 'Desktop',
            p_display_seq => 10,
            p_use_auto_detect => false,
            p_is_default => true,
            p_theme_id => :theme_number,
            p_home_url => 'f?p=' || :app_id || ':1',
            p_built_with_love => false,
            p_auto_dismiss_success_msg => true
          );

          wwv_flow_imp.create_page(
            p_id => :page_id,
            p_flow_id => :app_id,
            p_user_interface_id => :ui_id,
            p_name => 'Home',
            p_alias => :page_alias,
            p_page_mode => 'NORMAL',
            p_step_title => :app_name,
            p_step_template => :page_template_id,
            p_media_type => 'text/html',
            p_include_apex_css_js_yn => 'N',
            p_html_page_header => '<style>html,body{margin:0;min-height:100%;}body{overflow:hidden;}iframe#rfp-scanner{width:100vw;height:100vh;border:0;display:block;background:#f5f4f2;}</style>',
            p_welcome_text => '<iframe id="rfp-scanner" title="' || :app_name || '" src="' || :iframe_src || '"></iframe><noscript><p><a href="' || :iframe_src || '">Open RFP Scanner</a></p></noscript>',
            p_page_is_protected_y_n => 'N',
            p_page_is_public_y_n => 'Y',
            p_protection_level => 'N',
            p_browser_cache => 'N',
            p_deep_linking => 'Y'
          );

          wwv_flow_imp.create_app_static_file(
            p_flow_id => :app_id,
            p_file_name => :html_file_name,
            p_mime_type => 'text/html',
            p_file_charset => 'utf-8',
            p_file_content => :html_blob
          );

          wwv_flow_imp.create_app_static_file(
            p_flow_id => :app_id,
            p_file_name => :json_file_name,
            p_mime_type => 'application/json',
            p_file_charset => 'utf-8',
            p_file_content => :json_blob
          );

          wwv_flow_imp.import_end(
            p_auto_install_sup_obj => false,
            p_is_component_import => false
          );
        end;
        """,
        workspace=args.workspace,
        app_id=args.app_id,
        owner=args.user.upper(),
        app_name=args.app_name,
        app_alias=args.app_alias,
        page_id=args.page_id,
        page_alias=args.page_alias,
        auth_id=auth_id,
        ui_id=ui_id,
        theme_component_id=theme_component_id,
        theme_number=theme_number,
        page_template_id=page_template_id,
        iframe_src=iframe_src,
        html_file_name=args.html_file.name,
        json_file_name=json_file_name,
        html_blob=html_bytes,
        json_blob=json_bytes,
    )
    connection.commit()


def main() -> int:
    args = parse_args()
    html_bytes = read_bytes(args.html_file)
    json_bytes = read_bytes(args.data_json)
    auth_id = args.app_id * 100000 + 10
    ui_id = args.app_id * 100000 + 20
    theme_component_id = args.app_id * 100000 + 30
    theme_number = 100
    page_template_id = args.app_id * 100000 + 40
    with connect(args) as connection:
        publish(
            connection,
            args,
            html_bytes,
            json_bytes,
            auth_id,
            ui_id,
            theme_component_id,
            theme_number,
            page_template_id,
        )

    workspace_path = args.workspace.lower()
    app_path = args.app_alias.lower()
    page_path = args.page_alias.lower()
    apex_base_url = args.apex_base_url.rstrip("/")
    page_url = f"{apex_base_url}/r/{workspace_path}/{app_path}/{page_path}"
    static_url = f"{apex_base_url}/r/{workspace_path}/{app_path}/files/static/v1/{args.html_file.name}"
    print(f"Published APEX app {args.app_id}: {args.app_name}")
    print(page_url)
    print(static_url)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
