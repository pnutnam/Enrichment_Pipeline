#!/bin/bash
echo "Checking sanity check enrichment status..."
echo "=========================================="

RUNNING=$(ps aux | grep "sanity_check_" | grep -v grep | wc -l)

if [ $RUNNING -eq 0 ]; then
    echo "✅ All sanity check processes COMPLETE!"
    echo ""
    echo "Completion messages:"
    for log in sanity_*.log; do
        tail -n 1 "$log" | grep -q "complete" && echo "  ✓ $log"
    done
else
    echo "⏳ Still running: $RUNNING processes"
    echo ""
    echo "Progress:"
    for log in sanity_*.log; do
        last_line=$(tail -n 1 "$log" | grep -E "---|\[" || echo "")
        if [ -n "$last_line" ]; then
            echo "  $log: $last_line"
        fi
    done
fi
