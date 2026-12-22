"""Check the mappings offline and against a disposable MariaDB installation."""

import os
import re
import unittest

from sqlalchemy import inspect, select
from sqlalchemy.orm import Session, configure_mappers

from database import TABLES, schema_path, transaction
from init_database import initialize
from models import MODELS, TABLE_MODELS, VIEW_MODELS, Brand
from orm import projection


class MappingTests(unittest.TestCase):
    def test_every_table_and_view_has_a_mapper(self):
        configure_mappers()
        schema = schema_path().read_text(encoding="utf-8-sig")
        tables = re.findall(r"CREATE TABLE IF NOT EXISTS `?(\w+)", schema)
        views = re.findall(r"SQL SECURITY INVOKER VIEW (\w+)", schema)
        self.assertEqual(set(tables), set(TABLE_MODELS))
        self.assertEqual(set(views), set(VIEW_MODELS))
        for name, model in MODELS.items():
            with self.subTest(name=name):
                mapper = inspect(model)
                self.assertTrue(mapper.primary_key)
                self.assertEqual(
                    len(mapper.relationships),
                    len(mapper.local_table.foreign_key_constraints),
                )


test_db = os.getenv("LOYALTY_TEST_DATABASE", "")


@unittest.skipUnless(
    test_db.startswith("rs_test") and test_db == os.getenv("LOYALTY_DB_NAME"),
    "Use a dedicated rs_test schema",
)
class DatabaseMappingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        initialize()

    def test_installed_schema_matches_mappings(self):
        with transaction() as db:
            self.assertIsInstance(db.session, Session)
            inspector = inspect(db.session.connection())
            self.assertEqual(set(inspector.get_table_names()), set(TABLE_MODELS))
            self.assertEqual(set(inspector.get_view_names()), set(VIEW_MODELS))
            for name, model in MODELS.items():
                with self.subTest(name=name):
                    mapper = inspect(model)
                    columns = inspector.get_columns(name)
                    self.assertEqual(
                        [c["name"] for c in columns], list(mapper.columns.keys())
                    )
                    db.session.execute(projection(model).limit(1)).all()
                    if name in VIEW_MODELS:
                        continue
                    self.assertEqual(
                        [c.key for c in mapper.primary_key],
                        inspector.get_pk_constraint(name)["constrained_columns"],
                    )
                    expected = {
                        (
                            tuple(fk["constrained_columns"]),
                            fk["referred_table"],
                            tuple(fk["referred_columns"]),
                            fk["options"].get("ondelete"),
                        )
                        for fk in inspector.get_foreign_keys(name)
                    }
                    mapped = {
                        (
                            tuple(fk.column_keys),
                            fk.referred_table.name,
                            tuple(e.column.name for e in fk.elements),
                            fk.ondelete,
                        )
                        for fk in mapper.local_table.foreign_key_constraints
                    }
                    self.assertEqual(expected, mapped)
            for table in TABLES:
                with self.subTest(projection=table):
                    db.list(table)

    def test_session_rolls_back_flushed_entity(self):
        from secrets import token_hex

        name = "rollback-" + token_hex(8)
        with self.assertRaisesRegex(RuntimeError, "cancel"):
            with transaction() as db:
                brand = Brand(brand_name=name)
                db.session.add(brand)
                db.session.flush()
                self.assertIs(db.session.get(Brand, brand.brand_id), brand)
                raise RuntimeError("cancel")
        with transaction() as db:
            self.assertIsNone(
                db.session.scalar(select(Brand).where(Brand.brand_name == name))
            )
