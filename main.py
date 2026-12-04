from modules.db.joined_procedure_records import (
    create_unified_points_table,
    create_unified_navaids_table,
)
from modules.dir_paths import MANIFEST_DIR, NAVDATA_DIR, VIDMAP_DIR
from modules.file_handler import check_path, delete_all_in_subdir
from modules.query_handler import create_table_and_indexes, query_db_one
from modules.manifest import Manifest
from modules.map_list import MapList

from cifparse import CIFP

import argparse
import os
import sqlite3

DB_FILE_PATH = f"{NAVDATA_DIR}/FAACIFP18.db"
CIFP_FILE_PATH = f"{NAVDATA_DIR}/FAACIFP18"
DEFAULT_MANIFEST_NAME = "manifest.json"


def purge_vidmaps() -> None:
    if check_path(VIDMAP_DIR):
        delete_all_in_subdir(".geojson", VIDMAP_DIR)


def purge_maplist() -> None:
    if check_path(VIDMAP_DIR):
        delete_all_in_subdir(".json", VIDMAP_DIR)


def refresh_database() -> None:
    c = CIFP(CIFP_FILE_PATH)
    c.parse()
    c.to_db(DB_FILE_PATH)

    connection = sqlite3.connect(DB_FILE_PATH)
    cursor = connection.cursor()
    create_table_and_indexes(cursor, create_unified_points_table())
    create_table_and_indexes(cursor, create_unified_navaids_table())
    connection.commit()
    connection.close()


def show_currency() -> None:
    connection = sqlite3.connect(DB_FILE_PATH)
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()
    result = query_db_one(cursor, "SELECT * FROM validity;")
    print(f"\nCurrent DB data valid\n{result["valid_from"]} - {result["valid_to"]}")
    connection.close()


def main():
    already_refreshed = False
    if os.path.exists(CIFP_FILE_PATH) and not os.path.exists(DB_FILE_PATH):
        refresh_database()
        already_refreshed = True

    parser = argparse.ArgumentParser(description="FacilityMapper")
    parser.add_argument(
        "-c", "--currency", action="store_true", help="show database currency"
    )
    parser.add_argument(
        "-p", "--purge", action="store_true", help="purge files from vidmaps dir"
    )
    parser.add_argument("-r", "--refresh", action="store_true", help="refresh database")
    parser.add_argument(
        "-m", "--manifest", type=str, help="user-defined manifest file name"
    )
    parser.add_argument(
        "-l", "--list", action="store_true", help="create STARS map list"
    )
    parser.add_argument("-n", "--nodraw", action="store_true", help="skip draw")
    args = parser.parse_args()
    should_show_currency = args.currency
    should_purge = args.purge
    should_refresh = args.refresh
    should_skip_draw = args.nodraw
    should_create_map_list = args.list
    alternate_manifest_file = args.manifest
    if should_show_currency:
        show_currency()
        return
    if should_purge:
        purge_vidmaps()
        purge_maplist()
    if should_refresh and not already_refreshed:
        refresh_database()

    if not should_skip_draw:
        connection = sqlite3.connect(DB_FILE_PATH)
        connection.row_factory = sqlite3.Row
        cursor = connection.cursor()

        manifest_file = DEFAULT_MANIFEST_NAME
        if alternate_manifest_file != None:
            manifest_file = f"{MANIFEST_DIR}/{alternate_manifest_file}"

        map_list = None
        if should_create_map_list:
            facility_file = os.path.basename(manifest_file)
            facility_id = os.path.splitext(facility_file)[0]
            map_list = MapList(facility_id)

        Manifest(cursor, manifest_file, map_list)

        if map_list is not None:
            map_list.write()
        connection.close()


if __name__ == "__main__":
    main()
