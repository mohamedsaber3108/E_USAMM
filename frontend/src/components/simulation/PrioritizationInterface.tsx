import { useState } from 'react';
import { DndContext, closestCenter, KeyboardSensor, PointerSensor, useSensor, useSensors, DragEndEvent } from '@dnd-kit/core';
import { arrayMove, SortableContext, sortableKeyboardCoordinates, verticalListSortingStrategy, useSortable } from '@dnd-kit/sortable';
import { CSS } from '@dnd-kit/utilities';
import { GripVertical, CheckCircle, Clock, AlertCircle } from 'lucide-react';
import { useLanguage } from '../../contexts/LanguageContext';
import LanguageToggle from '../LanguageToggle';
import HintButton from './HintButton';

interface PrioritizationItem {
  id: string;
  title: string;
  title_ar?: string;
  description: string;
  description_ar?: string;
  urgency?: 'low' | 'medium' | 'high' | 'critical';
  impact?: 'low' | 'medium' | 'high';
  effort?: 'low' | 'medium' | 'high';
}

interface PrioritizationTask {
  id: number;
  title: string;
  title_ar?: string;
  description: string;
  description_ar?: string;
  input_type: 'prioritization';
  options: PrioritizationItem[];
  constraints: {
    criteria?: string[];
    must_rank_all?: boolean;
  };
  context: any;
}

interface PrioritizationInterfaceProps {
  sessionId: number;
  tasks: PrioritizationTask[];
  onSubmitTask: (taskId: number, response: any) => void;
}

const URGENCY_COLORS = {
  low: 'bg-blue-900/30 border-blue-500/50',
  medium: 'bg-yellow-900/30 border-yellow-500/50',
  high: 'bg-orange-900/30 border-orange-500/50',
  critical: 'bg-red-900/30 border-red-500/50'
};

const URGENCY_ICONS = {
  low: <Clock className="w-4 h-4 text-blue-400" />,
  medium: <Clock className="w-4 h-4 text-yellow-400" />,
  high: <AlertCircle className="w-4 h-4 text-orange-400" />,
  critical: <AlertCircle className="w-4 h-4 text-red-400" />
};

function SortableItem({ item }: { item: PrioritizationItem & { rank: number } }) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({
    id: item.id
  });

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
    opacity: isDragging ? 0.5 : 1
  };

  return (
    <div
      ref={setNodeRef}
      style={style}
      className={`bg-gray-800 rounded-lg border-2 ${
        item.urgency ? URGENCY_COLORS[item.urgency] : 'border-gray-700'
      } p-4 cursor-move hover:shadow-lg transition`}
    >
      <div className="flex items-start gap-3">
        <div
          {...attributes}
          {...listeners}
          className="cursor-grab active:cursor-grabbing mt-1"
        >
          <GripVertical className="w-5 h-5 text-gray-500" />
        </div>

        <div className="flex-shrink-0 w-8 h-8 rounded-full bg-indigo-600 flex items-center justify-center font-bold text-lg">
          {item.rank}
        </div>

        <div className="flex-1">
          <h3 className="font-semibold text-lg mb-1">{item.title}</h3>
          <p className="text-sm text-gray-400 mb-3">{item.description}</p>

          <div className="flex flex-wrap gap-2">
            {item.urgency && (
              <div className="flex items-center gap-1 px-2 py-1 bg-gray-900/50 rounded text-xs">
                {URGENCY_ICONS[item.urgency]}
                <span className="capitalize">{item.urgency} urgency</span>
              </div>
            )}
            {item.impact && (
              <div className="px-2 py-1 bg-gray-900/50 rounded text-xs">
                <span className="capitalize">{item.impact}</span> impact
              </div>
            )}
            {item.effort && (
              <div className="px-2 py-1 bg-gray-900/50 rounded text-xs">
                <span className="capitalize">{item.effort}</span> effort
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function getTaskItems(task: PrioritizationTask): PrioritizationItem[] {
  if (task.options && task.options.length > 0) {
    return task.options.map((opt, idx) => ({
      id: opt.id || `item_${idx}`,
      title: opt.title || opt.label || `Item ${idx + 1}`,
      description: opt.description || '',
      urgency: opt.urgency,
      impact: opt.impact,
      effort: opt.effort,
    }));
  }
  const desc = task.description.toLowerCase();
  if (desc.includes('audience') || desc.includes('segment') || desc.includes('customer')) {
    return [
      { id: 'enterprise', title: 'Enterprise Clients', description: 'Large companies with high budget potential', urgency: 'high', impact: 'high', effort: 'high' },
      { id: 'smb', title: 'Small-Medium Businesses', description: 'Growing businesses with moderate budgets', urgency: 'medium', impact: 'medium', effort: 'medium' },
      { id: 'startup', title: 'Startups & Scale-ups', description: 'Fast-moving teams seeking growth tools', urgency: 'high', impact: 'medium', effort: 'low' },
      { id: 'freelancer', title: 'Freelancers & Solopreneurs', description: 'Individual professionals with limited budgets', urgency: 'low', impact: 'low', effort: 'low' },
      { id: 'education', title: 'Educational Institutions', description: 'Schools and universities seeking tools', urgency: 'medium', impact: 'medium', effort: 'medium' },
    ];
  }
  if (desc.includes('feature') || desc.includes('product') || desc.includes('develop')) {
    return [
      { id: 'feature_a', title: 'Core Feature Enhancement', description: 'Improve existing core functionality', urgency: 'high', impact: 'high', effort: 'medium' },
      { id: 'feature_b', title: 'New Integration', description: 'Build integration with popular platform', urgency: 'medium', impact: 'high', effort: 'high' },
      { id: 'feature_c', title: 'UX Improvement', description: 'Redesign key user flows', urgency: 'medium', impact: 'medium', effort: 'medium' },
      { id: 'feature_d', title: 'Performance Optimization', description: 'Speed up loading and response times', urgency: 'high', impact: 'medium', effort: 'low' },
      { id: 'feature_e', title: 'Mobile Experience', description: 'Improve mobile app experience', urgency: 'low', impact: 'medium', effort: 'high' },
    ];
  }
  return [
    { id: 'priority_1', title: 'High-Impact Initiative', description: 'Major strategic project with broad impact', urgency: 'high', impact: 'high', effort: 'high' },
    { id: 'priority_2', title: 'Quick Win', description: 'Easy to implement with immediate results', urgency: 'medium', impact: 'medium', effort: 'low' },
    { id: 'priority_3', title: 'Growth Investment', description: 'Long-term growth opportunity', urgency: 'low', impact: 'high', effort: 'medium' },
    { id: 'priority_4', title: 'Operational Fix', description: 'Resolve ongoing operational friction', urgency: 'high', impact: 'low', effort: 'low' },
    { id: 'priority_5', title: 'Innovation Project', description: 'Experimental initiative with uncertain payoff', urgency: 'low', impact: 'medium', effort: 'medium' },
  ];
}

export const PrioritizationInterface: React.FC<PrioritizationInterfaceProps> = ({
  sessionId,
  tasks,
  onSubmitTask
}) => {
  const { language } = useLanguage();
  const [activeTask, setActiveTask] = useState<PrioritizationTask | null>(
    tasks.length > 0 ? tasks[0] : null
  );
  const [items, setItems] = useState<(PrioritizationItem & { rank: number })[]>(
    activeTask ? getTaskItems(activeTask).map((opt, idx) => ({ ...opt, rank: idx + 1 })) : []
  );

  const getLocalizedText = (obj: any, field: string) => {
    if (language === 'ar' && obj[`${field}_ar`]) {
      return obj[`${field}_ar`];
    }
    return obj[field] || '';
  };

  const sensors = useSensors(
    useSensor(PointerSensor),
    useSensor(KeyboardSensor, {
      coordinateGetter: sortableKeyboardCoordinates
    })
  );

  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;

    if (over && active.id !== over.id) {
      setItems((items) => {
        const oldIndex = items.findIndex((item) => item.id === active.id);
        const newIndex = items.findIndex((item) => item.id === over.id);
        const newItems = arrayMove(items, oldIndex, newIndex);

        // Update ranks
        return newItems.map((item, idx) => ({ ...item, rank: idx + 1 }));
      });
    }
  };

  const handleSubmit = () => {
    if (!activeTask) return;

    onSubmitTask(activeTask.id, {
      type: 'prioritization',
      ranked_items: items.map((item, idx) => ({
        id: item.id,
        rank: idx + 1,
        title: item.title
      }))
    });

    const nextTask = tasks.find(t => t.id !== activeTask.id);
    if (nextTask) {
      setActiveTask(nextTask);
      setItems(getTaskItems(nextTask).map((opt, idx) => ({ ...opt, rank: idx + 1 })));
    } else {
      setActiveTask(null);
      setItems([]);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-purple-900 via-slate-900 to-purple-900 text-white p-6">
      <div className="max-w-4xl mx-auto">
        <div className="flex justify-end mb-4">
          <LanguageToggle />
        </div>
        <h1 className="text-3xl font-bold mb-6">Task Prioritization</h1>

        {activeTask ? (
          <div className="space-y-6">
            {/* Task Header */}
            <div className="bg-gray-800/50 rounded-xl p-6 border border-gray-700">
              <h2 className="text-2xl font-bold mb-3">{getLocalizedText(activeTask, 'title')}</h2>
              <p className="text-gray-400 mb-4">{getLocalizedText(activeTask, 'description')}</p>

              {activeTask.constraints.criteria && activeTask.constraints.criteria.length > 0 && (
                <div className="mt-4">
                  <div className="text-sm font-semibold text-gray-400 mb-2">Consider these criteria:</div>
                  <div className="flex flex-wrap gap-2">
                    {activeTask.constraints.criteria.map((criterion, idx) => (
                      <div
                        key={idx}
                        className="px-3 py-1 bg-purple-900/50 rounded-full text-sm border border-purple-500/30"
                      >
                        {criterion}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Instructions */}
            <div className="bg-blue-900/20 rounded-xl p-4 border-2 border-blue-500/30">
              <div className="flex items-start gap-3">
                <div className="text-2xl">💡</div>
                <div>
                  <div className="font-semibold text-blue-200 mb-1">How to prioritize:</div>
                  <p className="text-sm text-blue-100">
                    Drag and drop the items below to rank them by priority. #1 is the highest priority.
                  </p>
                </div>
              </div>
            </div>

            {/* Sortable List */}
            <div className="space-y-3">
              <DndContext
                sensors={sensors}
                collisionDetection={closestCenter}
                onDragEnd={handleDragEnd}
              >
                <SortableContext items={items.map(i => i.id)} strategy={verticalListSortingStrategy}>
                  {items.map((item) => (
                    <SortableItem key={item.id} item={item} />
                  ))}
                </SortableContext>
              </DndContext>
            </div>

            {/* Submit Button */}
            <div className="flex justify-end gap-3">
              <HintButton sessionId={sessionId} taskId={activeTask.id} />
              <button
                onClick={handleSubmit}
                className="px-8 py-4 bg-purple-600 hover:bg-purple-700 rounded-lg font-semibold text-lg transition flex items-center gap-2"
              >
                <CheckCircle className="w-5 h-5" />
                Submit Ranking
              </button>
            </div>
          </div>
        ) : (
          <div className="bg-gray-800/50 rounded-xl p-12 border border-gray-700 text-center">
            <div className="text-6xl mb-4">✅</div>
            <div className="text-xl font-bold mb-2">All Prioritization Complete</div>
            <div className="text-gray-400">No pending ranking tasks</div>
          </div>
        )}

        {/* Task Queue */}
        {tasks.length > 1 && (
          <div className="mt-6 p-4 bg-gray-800/30 rounded-xl border border-gray-700">
            <h3 className="text-sm font-semibold text-gray-400 mb-2">Pending Tasks</h3>
            <div className="flex gap-2 overflow-x-auto">
              {tasks.slice(1).map((task) => (
                <div
                  key={task.id}
                  className="px-4 py-2 bg-gray-700 rounded-lg text-sm whitespace-nowrap"
                >
                  🎯 {task.title}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default PrioritizationInterface;
