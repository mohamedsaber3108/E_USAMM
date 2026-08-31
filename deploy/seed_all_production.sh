#!/bin/bash
# =============================================================================
# E-USAM Production Seed Script
# Run this on the production server after pulling the latest code.
# Usage: bash deploy/seed_all_production.sh [--dry-run]
# =============================================================================
set -e

DRY_RUN=""
if [ "$1" = "--dry-run" ]; then
    DRY_RUN="--dry-run"
    echo "*** DRY RUN MODE — no data will be written ***"
fi

MANAGE="uv run python manage.py"
cd "$(dirname "$0")/../backend"

echo ""
echo "========================================="
echo "  Step 1: Seed Courses (56+ courses)"
echo "========================================="
for cmd in \
    load_sample_courses \
    seed_courses \
    seed_course_2 \
    seed_new_courses \
    seed_courses_batch2 \
    seed_courses_batch3 \
    seed_courses_batch4 \
    seed_courses_batch5 \
    seed_courses_batch6 \
    seed_courses_batch7 \
    seed_courses_batch8 \
    seed_courses_batch9 \
    seed_courses_batch10 \
    seed_courses_batch11 \
    seed_courses_batch12 \
    seed_courses_batch13 \
    seed_courses_batch14 \
    seed_courses_batch15 \
    seed_courses_batch16 \
    seed_courses_batch17; do
    echo ""
    echo "--- Running: $cmd ---"
    $MANAGE $cmd $DRY_RUN 2>&1 || echo "  (command $cmd failed or not found)"
done

echo ""
echo "========================================="
echo "  Step 2: Seed Simulation Template Shells"
echo "========================================="
for cmd in \
    seed_simulations \
    seed_marketing_simulations \
    seed_data_analysis_simulations \
    seed_entrepreneurship_simulations \
    seed_product_management_simulations \
    seed_soft_skills_simulations \
    seed_freelancing_simulations \
    seed_business_strategy_simulations \
    seed_uiux_design_simulations \
    seed_diverse_types; do
    echo ""
    echo "--- Running: $cmd ---"
    $MANAGE $cmd $DRY_RUN 2>&1 || echo "  (command $cmd failed or not found)"
done

echo ""
echo "========================================="
echo "  Step 3: Seed Simulation Phases"
echo "========================================="
for cmd in \
    seed_cybersecurity_phases \
    seed_cybersecurity_phases_beginner \
    seed_cybersecurity_phases_intermediate \
    seed_cybersecurity_phases_advanced_a \
    seed_cybersecurity_phases_advanced_b \
    seed_ai_ml_phases \
    seed_marketing_phases \
    seed_marketing_phases_remaining \
    seed_data_analysis_phases_1 \
    seed_data_analysis_phases_2 \
    seed_data_analysis_phases_3 \
    seed_entrepreneurship_phases_1 \
    seed_entrepreneurship_phases_2 \
    seed_entrepreneurship_phases_3 \
    seed_product_management_phases_1 \
    seed_product_management_phases_2 \
    seed_product_management_phases_3 \
    seed_soft_skills_phases_1 \
    seed_soft_skills_phases_2 \
    seed_soft_skills_phases_3 \
    seed_freelancing_phases_1 \
    seed_freelancing_phases_2 \
    seed_freelancing_phases_3 \
    seed_business_strategy_phases_1 \
    seed_business_strategy_phases_2 \
    seed_business_strategy_phases_3 \
    seed_design_phases_1 \
    seed_design_phases_2 \
    seed_design_phases_3 \
    seed_diverse_types_phases_1 \
    seed_diverse_types_phases_2 \
    seed_diverse_types_phases_3; do
    echo ""
    echo "--- Running: $cmd ---"
    $MANAGE $cmd $DRY_RUN 2>&1 || echo "  (command $cmd failed or not found)"
done

echo ""
echo "========================================="
echo "  Step 4: Backfill Endings"
echo "========================================="
echo "--- Running: backfill_simulation_endings (cybersecurity) ---"
$MANAGE backfill_simulation_endings $DRY_RUN 2>&1 || echo "  (skipped — fixture files may not exist)"

echo "--- Running: backfill_all_endings (all domains) ---"
$MANAGE backfill_all_endings $DRY_RUN 2>&1 || echo "  (command failed)"

echo ""
echo "========================================="
echo "  Step 5: Backfill Arabic Narratives"
echo "========================================="
echo "--- Running: backfill_phase_narrative_ar (cybersecurity) ---"
$MANAGE backfill_phase_narrative_ar $DRY_RUN 2>&1 || echo "  (skipped — fixture files may not exist)"

echo "--- Running: backfill_all_narrative_ar (all domains) ---"
$MANAGE backfill_all_narrative_ar $DRY_RUN 2>&1 || echo "  (command failed)"

echo ""
echo "========================================="
echo "  COMPLETE"
echo "========================================="
echo "All seed commands have been executed."
echo "Verify at: https://edu.usamif.com/api/v1/simulations/templates/"
