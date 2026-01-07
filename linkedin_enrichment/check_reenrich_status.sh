#!/bin/bash
# Check if final re-enrichment processes are still running

echo "Checking final re-enrichment status..."
echo "========================================"

# Check for running processes
RUNNING=$(ps aux | grep -E "final_reenrich_(153|165)" | grep -v grep | wc -l)

if [ $RUNNING -eq 0 ]; then
    echo "✅ All re-enrichment processes COMPLETE!"
    echo ""
    echo "Final logs:"
    tail -n 3 final_reenrich_153.log
    echo "---"
    tail -n 3 final_reenrich_165.log
else
    echo "⏳ Still running: $RUNNING processes"
    echo ""
    echo "Account 153 status:"
    tail -n 2 final_reenrich_153.log | grep -E "---|\[" || echo "  Processing..."
    echo ""
    echo "Account 165 status:"
    tail -n 2 final_reenrich_165.log | grep -E "---|\[" || echo "  Processing..."
fi
