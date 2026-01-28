#!/bin/bash
# Audio Check Script for Alabama Dialect Recordings
# Validates downloaded audio files: existence, size, format

BASE_DIR="alabama_dialect_archive"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Counters
TOTAL=14
PASSED=0
WARNINGS=0
ERRORS=0

# Arrays to store results
declare -a ERROR_LIST
declare -a WARNING_LIST
declare -a FILE_SIZES

# Expected recordings
RECORDINGS=(
    "alabama-1" "alabama-2" "alabama-3" "alabama-4" "alabama-5"
    "alabama-6" "alabama-7" "alabama-8" "alabama-9" "alabama-10"
    "alabama-11" "alabama-12" "alabama-13" "alabama-14"
)

echo "============================================================"
echo "ALABAMA DIALECT ARCHIVE - AUDIO FILE CHECKER"
echo "============================================================"

check_recording() {
    local ID=$1
    local REC_DIR="$BASE_DIR/$ID"
    local MP3_FILE="$REC_DIR/$ID.mp3"
    local CSV_FILE="$REC_DIR/$ID.csv"
    local STATUS="PASSED"
    
    echo ""
    echo "============================================================"
    echo "Checking: $ID"
    echo "============================================================"
    
    # Check if audio file exists
    if [ ! -f "$MP3_FILE" ]; then
        echo -e "${RED}✗ MISSING: $ID.mp3${NC}"
        ERROR_LIST+=("$ID: Audio file missing")
        ((ERRORS++))
        return 1
    fi
    echo -e "${GREEN}✓ File exists: $ID.mp3${NC}"
    
    # Check file size
    FILE_SIZE=$(stat -f%z "$MP3_FILE" 2>/dev/null || stat -c%s "$MP3_FILE" 2>/dev/null)
    SIZE_KB=$((FILE_SIZE / 1024))
    FILE_SIZES+=("$ID:$SIZE_KB")
    
    if [ "$FILE_SIZE" -lt 10000 ]; then
        echo -e "${RED}✗ File too small: $FILE_SIZE bytes${NC}"
        ERROR_LIST+=("$ID: File too small ($FILE_SIZE bytes)")
        ((ERRORS++))
        return 1
    fi
    echo -e "${GREEN}✓ File size OK: $SIZE_KB KB${NC}"
    
    # Check MP3 format (first 3 bytes)
    HEADER=$(xxd -l 3 -p "$MP3_FILE" 2>/dev/null)
    if [[ "$HEADER" == 494433* ]]; then
        FORMAT="MP3 (ID3)"
        echo -e "${GREEN}✓ Format valid: $FORMAT${NC}"
    elif [[ "$HEADER" == fffb* ]] || [[ "$HEADER" == fff3* ]]; then
        FORMAT="MP3 (Frame)"
        echo -e "${GREEN}✓ Format valid: $FORMAT${NC}"
    elif [[ "$HEADER" == 524946* ]]; then
        FORMAT="RIFF/WAV"
        echo -e "${GREEN}✓ Format valid: $FORMAT${NC}"
    else
        FORMAT="Unknown ($HEADER)"
        echo -e "${YELLOW}⚠ Format issue: $FORMAT${NC}"
        WARNING_LIST+=("$ID: Unknown format ($HEADER)")
        ((WARNINGS++))
        STATUS="PASSED WITH WARNINGS"
    fi
    
    # Check CSV file
    if [ ! -f "$CSV_FILE" ]; then
        echo -e "${YELLOW}⚠ CSV file missing${NC}"
        WARNING_LIST+=("$ID: CSV metadata missing")
        ((WARNINGS++))
        STATUS="PASSED WITH WARNINGS"
    else
        # Extract metadata from CSV (skip header, get second line)
        METADATA=$(tail -n 1 "$CSV_FILE" | cut -d',' -f6-8)
        echo -e "${GREEN}✓ Metadata: $METADATA${NC}"
    fi
    
    # Overall status
    if [ "$STATUS" = "PASSED" ]; then
        echo -e "\n${GREEN}✓ $ID: PASSED${NC}"
        ((PASSED++))
    else
        echo -e "\n${YELLOW}⚠ $ID: $STATUS${NC}"
        ((PASSED++))
    fi
}

# Check if base directory exists
if [ ! -d "$BASE_DIR" ]; then
    echo -e "${RED}Error: Directory '$BASE_DIR' not found!${NC}"
    echo "Please run the download script first."
    exit 1
fi

# Run checks on all recordings
for REC_ID in "${RECORDINGS[@]}"; do
    check_recording "$REC_ID"
done

# Print summary
echo ""
echo "============================================================"
echo "SUMMARY REPORT"
echo "============================================================"
echo ""
echo "Total recordings expected: $TOTAL"
echo -e "${GREEN}✓ Passed: $PASSED${NC}"
echo -e "${YELLOW}⚠ Warnings: $WARNINGS${NC}"
echo -e "${RED}✗ Errors: $ERRORS${NC}"

if [ ${#WARNING_LIST[@]} -gt 0 ]; then
    echo ""
    echo "⚠ WARNINGS:"
    for warning in "${WARNING_LIST[@]}"; do
        echo "  - $warning"
    done
fi

if [ ${#ERROR_LIST[@]} -gt 0 ]; then
    echo ""
    echo "✗ ERRORS:"
    for error in "${ERROR_LIST[@]}"; do
        echo "  - $error"
    done
fi

if [ $ERRORS -eq 0 ] && [ $WARNINGS -eq 0 ]; then
    echo ""
    echo "🎉 ALL CHECKS PASSED!"
elif [ $ERRORS -eq 0 ]; then
    echo ""
    echo "✓ All files present, but some warnings"
fi

# Calculate total size
TOTAL_SIZE=0
for entry in "${FILE_SIZES[@]}"; do
    SIZE=${entry#*:}
    TOTAL_SIZE=$((TOTAL_SIZE + SIZE))
done
TOTAL_MB=$((TOTAL_SIZE / 1024))

echo ""
echo "Total size: $TOTAL_MB MB"

# File details table
echo ""
echo "------------------------------------------------------------"
echo "FILE DETAILS:"
echo "------------------------------------------------------------"
printf "%-15s %-12s %-20s\n" "Recording ID" "Size (KB)" "Status"
echo "------------------------------------------------------------"

for entry in "${FILE_SIZES[@]}"; do
    ID=${entry%:*}
    SIZE=${entry#*:}
    printf "%-15s %-12s %-20s\n" "$ID" "$SIZE" "OK"
done

echo "============================================================"
echo ""

# Save report to file
REPORT_FILE="audio_check_report.txt"
{
    echo "============================================================"
    echo "ALABAMA DIALECT ARCHIVE - AUDIO CHECK REPORT"
    echo "============================================================"
    echo ""
    echo "Total recordings: $TOTAL"
    echo "Passed: $PASSED"
    echo "Warnings: $WARNINGS"
    echo "Errors: $ERRORS"
    echo ""
    echo "------------------------------------------------------------"
    printf "%-15s %-12s\n" "Recording ID" "Size (KB)"
    echo "------------------------------------------------------------"
    for entry in "${FILE_SIZES[@]}"; do
        ID=${entry%:*}
        SIZE=${entry#*:}
        printf "%-15s %-12s\n" "$ID" "$SIZE"
    done
    
    if [ ${#ERROR_LIST[@]} -gt 0 ]; then
        echo ""
        echo "ERRORS:"
        for error in "${ERROR_LIST[@]}"; do
            echo "  - $error"
        done
    fi
    
    if [ ${#WARNING_LIST[@]} -gt 0 ]; then
        echo ""
        echo "WARNINGS:"
        for warning in "${WARNING_LIST[@]}"; do
            echo "  - $warning"
        done
    fi
} > "$REPORT_FILE"

echo "Report saved to: $REPORT_FILE"

