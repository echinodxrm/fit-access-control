# services/group_service.py

import database as db


def create_group(name, schedule):
    return db.add_group(name, schedule)


def get_all_groups():
    return db.get_groups()


def delete_group(group_id):
    return db.delete_group(group_id)