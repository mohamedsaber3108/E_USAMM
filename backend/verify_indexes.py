#!/usr/bin/env python
"""
Verify Database Indexes for E-USAM Platform

This script checks that all required indexes exist in the database.

Run with: python verify_indexes.py
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

django.setup()

import logging
from django.db import connection

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def verify_indexes():
    """Verify that all required indexes exist."""
    logger.info("=" * 60)
    logger.info("VERIFYING DATABASE INDEXES")
    logger.info("=" * 60)

    with connection.cursor() as cursor:
        # Get all indexes
        cursor.execute("""
            SELECT 
                tablename,
                indexname,
                indexdef
            FROM pg_indexes
            WHERE schemaname = 'public'
            ORDER BY tablename, indexname
        """)

        indexes = cursor.fetchall()

        # Group by table
        table_indexes = {}
        for table, index_name, index_def in indexes:
            if table not in table_indexes:
                table_indexes[table] = []
            table_indexes[table].append((index_name, index_def))

        # Check required indexes
        required_indexes = {
            "users_user": ["email"],
            "courses_course": ["slug"],
            "courses_courseenrollment": ["user", "course"],
            "courses_certificate": ["certificate_id"],
        }

        errors = []

        for table, required_fields in required_indexes.items():
            logger.info(f"\n📋 Table: {table}")

            if table not in table_indexes:
                errors.append(f"Table {table} has no indexes!")
                logger.error(f"  ❌ Table not found or no indexes")
                continue

            table_index_list = table_indexes[table]
            logger.info(f"  Found {len(table_index_list)} indexes:")

            for idx_name, idx_def in table_index_list:
                logger.info(f"    - {idx_name}")

            # Check if required fields are indexed
            for field in required_fields:
                found = any(
                    field.lower() in idx_def.lower() for _, idx_def in table_index_list
                )
                if found:
                    logger.info(f"  ✓ Index exists for field: {field}")
                else:
                    errors.append(f"Missing index on {table}.{field}")
                    logger.error(f"  ❌ Missing index for field: {field}")

        # Summary
        logger.info("\n" + "=" * 60)
        logger.info("SUMMARY")
        logger.info("=" * 60)

        if errors:
            logger.error(f"\n❌ {len(errors)} ERROR(S) FOUND:\n")
            for error in errors:
                logger.error(f"  - {error}")
            return False
        else:
            logger.info("\n✅ ALL REQUIRED INDEXES EXIST!\n")

            # Print all indexes for reference
            logger.info("\n📋 ALL INDEXES IN DATABASE:")
            for table, idx_list in sorted(table_indexes.items()):
                logger.info(f"\n  {table}:")
                for idx_name, idx_def in idx_list:
                    logger.info(f"    - {idx_name}")

            return True


if __name__ == "__main__":
    success = verify_indexes()
    sys.exit(0 if success else 1)
