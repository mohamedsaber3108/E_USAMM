import { useState, useRef, lazy, Suspense } from 'react';
import { motion } from 'framer-motion';
import { Loader2, Send, MessageSquare } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { withSimA11y } from './SimA11y';

const LazyCodeSandbox = lazy(() => import('../CodeSandbox'));

interface NarrativeInterfaceProps {
  narrative: string;
  phase: any;
  onDecision: (decision: any) => void;
  isDeciding: boolean;
}

const NarrativeInterface = ({
  narrative,
  phase,
  onDecision,
  isDeciding,
}: NarrativeInterfaceProps) => {
  const { t } = useTranslation();
  const [selectedAction, setSelectedAction] = useState<string | null>(null);
  const [textInput, setTextInput] = useState('');
  const [conversationMessages, setConversationMessages] = useState<
    { role: 'user' | 'npc'; text: string }[]
  >([]);
  const [hybridAction, setHybridAction] = useState<string | null>(null);
  const [hybridText, setHybridText] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const handleActionClick = (actionId: string) => {
    if (isDeciding) return;
    setSelectedAction(actionId);
    onDecision({ action_id: actionId });
  };

  const handleOpenEndedSubmit = () => {
    if (isDeciding || !textInput.trim()) return;
    onDecision({ text: textInput.trim(), decision_type: 'open_ended' });
  };

  const handleCodeSubmit = (code: string, output: string) => {
    if (isDeciding) return;
    onDecision({ code, output, decision_type: 'code' });
  };

  const handleConversationSubmit = () => {
    if (isDeciding || !textInput.trim()) return;
    const message = textInput.trim();
    setConversationMessages((prev) => [...prev, { role: 'user', text: message }]);
    setTextInput('');
    onDecision({ message, conversation_history: conversationMessages, decision_type: 'conversation' });
  };

  const handleHybridSubmit = () => {
    if (isDeciding || (!hybridAction && !hybridText.trim())) return;
    onDecision({
      action_id: hybridAction,
      text: hybridText.trim(),
      decision_type: 'hybrid',
    });
  };

  if (!phase) {
    return (
      <div className="text-center text-gray-400">
        <Loader2 className="w-8 h-8 animate-spin mx-auto mb-2" />
        <p>{t('simulation.loadingPhase', 'Loading phase...')}</p>
      </div>
    );
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="max-w-4xl mx-auto"
    >
      {/* Phase Title */}
      <div className="mb-6">
        <h2 className="text-3xl font-bold text-white mb-2">{phase.title}</h2>
        <div className="h-1 w-24 bg-gradient-to-r from-blue-500 to-purple-500 rounded-full" />
      </div>

      {/* Narrative Text */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.2 }}
        className="bg-gray-800/50 backdrop-blur-sm rounded-xl p-8 mb-8 border border-gray-700"
      >
        <div className="prose prose-invert max-w-none">
          {narrative.split('\n\n').map((paragraph, idx) => (
            <p key={idx} className="text-gray-300 leading-relaxed mb-4 last:mb-0">
              {paragraph}
            </p>
          ))}
        </div>
      </motion.div>

      {/* Input Mode: Choices */}
      {phase.input_mode === 'choices' && phase.available_actions && (
        <ChoicesInput
          actions={phase.available_actions}
          selectedAction={selectedAction}
          isDeciding={isDeciding}
          onSelect={handleActionClick}
        />
      )}

      {/* Input Mode: Open-ended */}
      {phase.input_mode === 'open_ended' && (
        <OpenEndedInput
          value={textInput}
          onChange={setTextInput}
          onSubmit={handleOpenEndedSubmit}
          isDeciding={isDeciding}
          textareaRef={textareaRef}
        />
      )}

      {/* Input Mode: Code */}
      {phase.input_mode === 'code' && (
        <CodeInput
          phase={phase}
          onSubmit={handleCodeSubmit}
          isDeciding={isDeciding}
        />
      )}

      {/* Input Mode: Conversation */}
      {phase.input_mode === 'conversation' && (
        <ConversationInput
          messages={conversationMessages}
          value={textInput}
          onChange={setTextInput}
          onSubmit={handleConversationSubmit}
          isDeciding={isDeciding}
          phase={phase}
        />
      )}

      {/* Input Mode: Hybrid (choices + text) */}
      {phase.input_mode === 'hybrid' && (
        <HybridInput
          actions={phase.available_actions}
          selectedAction={hybridAction}
          onSelectAction={setHybridAction}
          textValue={hybridText}
          onTextChange={setHybridText}
          onSubmit={handleHybridSubmit}
          isDeciding={isDeciding}
        />
      )}

      {/* Time limit indicator */}
      {phase.time_limit_seconds && (
        <div className="mt-6 text-center">
          <p className="text-yellow-500 text-sm">
            ⏱️ {t('simulation.timeLimit', 'Time limit')}: {Math.floor(phase.time_limit_seconds / 60)} {t('simulation.minutes', 'minutes')}
          </p>
        </div>
      )}
    </motion.div>
  );
};

/* ─── Sub-components ─── */

function ChoicesInput({
  actions,
  selectedAction,
  isDeciding,
  onSelect,
}: {
  actions: any[];
  selectedAction: string | null;
  isDeciding: boolean;
  onSelect: (id: string) => void;
}) {
  const { t } = useTranslation();
  return (
    <div className="space-y-4">
      <h3 className="text-lg font-semibold text-gray-300 mb-4">
        {t('simulation.whatWillYouDo', 'What will you do?')}
      </h3>
      {actions.map((action: any, idx: number) => (
        <motion.button
          key={action.id}
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.3 + idx * 0.1 }}
          onClick={() => onSelect(action.id)}
          disabled={isDeciding}
          className={`
            w-full text-start p-6 rounded-xl border-2 transition-all
            ${
              selectedAction === action.id
                ? 'border-blue-500 bg-blue-500/10'
                : 'border-gray-700 bg-gray-800/30 hover:border-gray-600 hover:bg-gray-800/50'
            }
            ${isDeciding ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'}
            backdrop-blur-sm
          `}
        >
          <div className="flex items-start gap-4">
            <div
              className={`
              flex-shrink-0 w-10 h-10 rounded-full flex items-center justify-center text-lg font-bold
              ${
                selectedAction === action.id
                  ? 'bg-blue-500 text-white'
                  : 'bg-gray-700 text-gray-400'
              }
            `}
            >
              {String.fromCharCode(65 + idx)}
            </div>
            <div className="flex-1">
              <h4 className="text-xl font-semibold text-white mb-2">
                {action.label}
              </h4>
              {action.description && (
                <p className="text-gray-400 text-sm">{action.description}</p>
              )}
            </div>
            {isDeciding && selectedAction === action.id && (
              <Loader2 className="w-6 h-6 animate-spin text-blue-500" />
            )}
          </div>
        </motion.button>
      ))}
    </div>
  );
}

function OpenEndedInput({
  value,
  onChange,
  onSubmit,
  isDeciding,
  textareaRef,
}: {
  value: string;
  onChange: (v: string) => void;
  onSubmit: () => void;
  isDeciding: boolean;
  textareaRef: React.RefObject<HTMLTextAreaElement | null>;
}) {
  const { t } = useTranslation();
  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.3 }}
      className="space-y-4"
    >
      <h3 className="text-lg font-semibold text-gray-300">
        {t('simulation.yourResponse', 'Your Response')}
      </h3>
      <textarea
        ref={textareaRef}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        disabled={isDeciding}
        placeholder={t('simulation.typeResponse', 'Type your response here...')}
        rows={6}
        className="w-full bg-gray-800/60 border border-gray-700 rounded-xl p-4 text-gray-200 placeholder-gray-500 focus:border-blue-500 focus:ring-1 focus:ring-blue-500 outline-none resize-y min-h-[120px]"
        onKeyDown={(e) => {
          if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
            onSubmit();
          }
        }}
      />
      <div className="flex items-center justify-between">
        <p className="text-gray-500 text-xs">
          {t('simulation.ctrlEnterSubmit', 'Ctrl+Enter to submit')}
        </p>
        <button
          onClick={onSubmit}
          disabled={isDeciding || !value.trim()}
          className="px-6 py-3 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition flex items-center gap-2"
        >
          {isDeciding ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            <Send className="w-4 h-4" />
          )}
          {t('simulation.submit', 'Submit')}
        </button>
      </div>
    </motion.div>
  );
}

function CodeInput({
  phase,
  onSubmit,
  isDeciding,
}: {
  phase: any;
  onSubmit: (code: string, output: string) => void;
  isDeciding: boolean;
}) {
  const language = phase.available_actions?.[0]?.language || phase.code_language || 'python';

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.3 }}
    >
      <Suspense
        fallback={
          <div className="flex items-center justify-center py-12">
            <Loader2 className="w-8 h-8 animate-spin text-blue-500" />
          </div>
        }
      >
        <LazyCodeSandbox
          language={language}
          initialCode={phase.available_actions?.[0]?.starter_code || ''}
          expectedOutput={phase.available_actions?.[0]?.expected_output}
          onSubmit={onSubmit}
          readOnly={isDeciding}
        />
      </Suspense>
    </motion.div>
  );
}

function ConversationInput({
  messages,
  value,
  onChange,
  onSubmit,
  isDeciding,
  phase,
}: {
  messages: { role: 'user' | 'npc'; text: string }[];
  value: string;
  onChange: (v: string) => void;
  onSubmit: () => void;
  isDeciding: boolean;
  phase: any;
}) {
  const { t } = useTranslation();
  const npcName = phase.available_actions?.[0]?.npc_name || phase.npc_name || t('simulation.npc', 'NPC');

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.3 }}
      className="space-y-4"
    >
      <h3 className="text-lg font-semibold text-gray-300 flex items-center gap-2">
        <MessageSquare className="w-5 h-5" />
        {t('simulation.conversationWith', 'Conversation with')} {npcName}
      </h3>

      {/* Chat messages */}
      <div className="bg-gray-800/60 border border-gray-700 rounded-xl p-4 max-h-[300px] overflow-y-auto space-y-3">
        {messages.length === 0 && (
          <p className="text-gray-500 text-sm italic">
            {t('simulation.startConversation', 'Start the conversation...')}
          </p>
        )}
        {messages.map((msg, idx) => (
          <div
            key={idx}
            className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            <div
              className={`max-w-[80%] px-4 py-2 rounded-lg ${
                msg.role === 'user'
                  ? 'bg-blue-600/30 border border-blue-500/30 text-blue-100'
                  : 'bg-gray-700/50 border border-gray-600/30 text-gray-200'
              }`}
            >
              <p className="text-xs font-medium mb-1 opacity-70">
                {msg.role === 'user' ? t('simulation.you', 'You') : npcName}
              </p>
              <p className="text-sm">{msg.text}</p>
            </div>
          </div>
        ))}
        {isDeciding && (
          <div className="flex justify-start">
            <div className="bg-gray-700/50 border border-gray-600/30 px-4 py-2 rounded-lg">
              <Loader2 className="w-4 h-4 animate-spin text-gray-400" />
            </div>
          </div>
        )}
      </div>

      {/* Input */}
      <div className="flex gap-2">
        <input
          type="text"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          disabled={isDeciding}
          placeholder={t('simulation.typeMessage', 'Type your message...')}
          className="flex-1 bg-gray-800/60 border border-gray-700 rounded-lg px-4 py-3 text-gray-200 placeholder-gray-500 focus:border-blue-500 focus:ring-1 focus:ring-blue-500 outline-none"
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault();
              onSubmit();
            }
          }}
        />
        <button
          onClick={onSubmit}
          disabled={isDeciding || !value.trim()}
          className="px-4 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition"
        >
          {isDeciding ? (
            <Loader2 className="w-5 h-5 animate-spin" />
          ) : (
            <Send className="w-5 h-5" />
          )}
        </button>
      </div>
    </motion.div>
  );
}

function HybridInput({
  actions,
  selectedAction,
  onSelectAction,
  textValue,
  onTextChange,
  onSubmit,
  isDeciding,
}: {
  actions: any[];
  selectedAction: string | null;
  onSelectAction: (id: string | null) => void;
  textValue: string;
  onTextChange: (v: string) => void;
  onSubmit: () => void;
  isDeciding: boolean;
}) {
  const { t } = useTranslation();
  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.3 }}
      className="space-y-6"
    >
      {/* Choices section */}
      {actions && actions.length > 0 && (
        <div className="space-y-3">
          <h3 className="text-lg font-semibold text-gray-300">
            {t('simulation.chooseApproach', 'Choose your approach')}
          </h3>
          <div className="grid gap-3">
            {actions.map((action: any) => (
              <button
                key={action.id}
                onClick={() =>
                  onSelectAction(selectedAction === action.id ? null : action.id)
                }
                disabled={isDeciding}
                className={`text-start p-4 rounded-lg border transition-all ${
                  selectedAction === action.id
                    ? 'border-blue-500 bg-blue-500/10'
                    : 'border-gray-700 bg-gray-800/30 hover:border-gray-600'
                } ${isDeciding ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'}`}
              >
                <h4 className="text-white font-medium">{action.label}</h4>
                {action.description && (
                  <p className="text-gray-400 text-sm mt-1">{action.description}</p>
                )}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Text section */}
      <div className="space-y-3">
        <h3 className="text-lg font-semibold text-gray-300">
          {t('simulation.addDetails', 'Add details or reasoning')}
        </h3>
        <textarea
          value={textValue}
          onChange={(e) => onTextChange(e.target.value)}
          disabled={isDeciding}
          placeholder={t('simulation.explainReasoning', 'Explain your reasoning or add custom details...')}
          rows={4}
          className="w-full bg-gray-800/60 border border-gray-700 rounded-xl p-4 text-gray-200 placeholder-gray-500 focus:border-blue-500 focus:ring-1 focus:ring-blue-500 outline-none resize-y"
        />
      </div>

      {/* Submit */}
      <div className="flex justify-end">
        <button
          onClick={onSubmit}
          disabled={isDeciding || (!selectedAction && !textValue.trim())}
          className="px-6 py-3 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition flex items-center gap-2"
        >
          {isDeciding ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            <Send className="w-4 h-4" />
          )}
          {t('simulation.submit', 'Submit')}
        </button>
      </div>
    </motion.div>
  );
}

export default withSimA11y(NarrativeInterface);
