#!/bin/bash
# Batch State Processor
# Processes states in batches, commits after each state

STATES=(
    "arizona" "arkansas" "california" "colorado" "connecticut"
    "delaware" "florida" "georgia" "hawaii" "idaho"
    "illinois" "indiana" "iowa" "kansas" "kentucky"
    "louisiana" "maine" "maryland" "massachusetts" "michigan"
    "minnesota" "mississippi" "missouri" "montana" "nebraska"
    "nevada" "new-hampshire" "new-jersey" "new-mexico" "new-york"
    "north-carolina" "north-dakota" "ohio" "oklahoma" "oregon"
    "pennsylvania" "rhode-island" "south-carolina" "south-dakota" "tennessee"
    "texas" "utah" "vermont" "virginia" "washington"
    "west-virginia" "wisconsin" "wyoming"
)

echo "=========================================="
echo "BATCH STATE PROCESSOR"
echo "=========================================="
echo "Total states to process: ${#STATES[@]}"
echo ""

for state in "${STATES[@]}"; do
    echo ""
    echo "=========================================="
    echo "Processing: $state"
    echo "=========================================="
    
    # Create template
    python3 scripts/discover_states.py --template "$state"
    
    # Check if config exists and has URLs
    CONFIG="states/$state/${state}_config.json"
    if [ -f "$CONFIG" ]; then
        # Check if URLs are placeholders
        if grep -q "YYYY" "$CONFIG"; then
            echo "⚠ $state: Needs URL discovery"
            echo "   Visit: https://www.dialectsarchive.com/$state"
            echo "   Use web search or browser DevTools to find MP3 URLs"
        else
            # Try to download
            python3 scripts/download_state.py "$state"
            
            # Check if complete
            if grep -q '"status": "complete"' "$CONFIG"; then
                # Commit
                git add "states/$state/"
                git commit -m "Add $state: recordings complete"
                echo "✅ $state: Complete and committed"
            fi
        fi
    fi
    
    sleep 1
done

echo ""
echo "=========================================="
echo "BATCH PROCESSING COMPLETE"
echo "=========================================="

