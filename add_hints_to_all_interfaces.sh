#!/bin/bash
# Quick script to add sessionId prop and HintButton to all task interfaces
# This is a reference - manual edits needed for each interface

echo "Task interfaces that need HintButton:"
echo "1. WorkspaceInterface.tsx - creation tasks"
echo "2. PrioritizationInterface.tsx - ranking tasks"
echo "3. CommunicationInterface.tsx - stakeholder messaging"
echo "4. AnalysisInterface.tsx - data analysis"
echo ""
echo "Each needs:"
echo "- Import HintButton"
echo "- Add sessionId to props"
echo "- Add <HintButton sessionId={sessionId} taskId={activeTask.id} /> next to submit button"
echo ""
echo "DynamicSimulationPlayer.tsx needs to pass sessionId={session.id} to each interface"
