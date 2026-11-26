import { useState, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import Editor from '@monaco-editor/react';
import { Button } from '@/components/ui/button';
import client from '@/api/client';

interface CodeSandboxProps {
  language?: string;
  initialCode?: string;
  expectedOutput?: string;
  onSubmit?: (code: string, output: string) => void;
  readOnly?: boolean;
}

const LANGUAGE_MAP: Record<string, string> = {
  python: 'python',
  javascript: 'javascript',
  typescript: 'typescript',
  java: 'java',
  c: 'c',
  cpp: 'cpp',
  'c++': 'cpp',
  go: 'go',
  rust: 'rust',
  bash: 'shell',
  sql: 'sql',
  html: 'html',
  css: 'css',
};

const DEFAULT_CODE: Record<string, string> = {
  python: '# Write your code here\n\n',
  javascript: '// Write your code here\n\n',
  typescript: '// Write your code here\n\n',
  java: 'public class Main {\n    public static void main(String[] args) {\n        // Write your code here\n    }\n}',
  c: '#include <stdio.h>\n\nint main() {\n    // Write your code here\n    return 0;\n}',
  cpp: '#include <iostream>\nusing namespace std;\n\nint main() {\n    // Write your code here\n    return 0;\n}',
  go: 'package main\n\nimport "fmt"\n\nfunc main() {\n    // Write your code here\n    fmt.Println("Hello")\n}',
  rust: 'fn main() {\n    // Write your code here\n    println!("Hello");\n}',
  bash: '#!/bin/bash\n# Write your code here\n',
  sql: '-- Write your SQL here\nSELECT 1;',
};

export default function CodeSandbox({
  language = 'python',
  initialCode,
  expectedOutput,
  onSubmit,
  readOnly = false,
}: CodeSandboxProps) {
  const { t } = useTranslation();
  const [code, setCode] = useState(initialCode || DEFAULT_CODE[language] || '// Write your code here\n');
  const [output, setOutput] = useState('');
  const [isRunning, setIsRunning] = useState(false);
  const [error, setError] = useState('');
  const [exitCode, setExitCode] = useState<number | null>(null);
  const [sandboxOff, setSandboxOff] = useState(false);

  const monacoLang = LANGUAGE_MAP[language] || 'plaintext';

  const runCode = useCallback(async () => {
    setIsRunning(true);
    setOutput('');
    setError('');
    setExitCode(null);

    try {
      const res = await client.post('/sandbox/execute/', {
        code,
        language,
      });

      const data = res.data;
      const stdout = data.output || '';
      const stderr = data.stderr || '';
      const compileErr = data.compile_output || '';

      if (compileErr) {
        setError(compileErr);
      } else if (stderr) {
        setError(stderr);
      }

      setOutput(stdout);
      setExitCode(data.exit_code);
    } catch (err: any) {
      if (err.response?.status === 403) {
        setSandboxOff(true);
        setError(t('common.sandboxOff'));
      } else {
        const msg = err.response?.data?.error || 'Execution failed';
        setError(msg);
      }
    } finally {
      setIsRunning(false);
    }
  }, [code, language, t]);

  const handleSubmit = () => {
    if (onSubmit) {
      onSubmit(code, output);
    }
  };

  return (
    <div className="border rounded-lg overflow-hidden bg-gray-900">
      {/* Toolbar */}
      <div className="flex items-center justify-between px-3 py-2 bg-gray-800 border-b border-gray-700">
        <div className="flex items-center gap-2">
          <span className="text-xs font-medium text-gray-300 uppercase">{language}</span>
          <span className="w-2 h-2 rounded-full bg-green-400" />
        </div>
        <div className="flex items-center gap-2">
          <Button
            size="sm"
            onClick={runCode}
            disabled={isRunning || readOnly || sandboxOff}
            aria-disabled={isRunning || readOnly || sandboxOff}
            className="bg-emerald-600 hover:bg-emerald-700 text-white text-xs h-7 px-3 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isRunning ? '⏳ Running...' : '▶ Run'}
          </Button>
          {onSubmit && (
            <Button
              size="sm"
              onClick={handleSubmit}
              disabled={!output && !error}
              className="bg-blue-600 hover:bg-blue-700 text-white text-xs h-7 px-3"
            >
              Submit
            </Button>
          )}
        </div>
      </div>

      {/* Editor */}
      <div className="h-[250px]">
        <Editor
          height="100%"
          language={monacoLang}
          value={code}
          onChange={(val) => setCode(val || '')}
          theme="vs-dark"
          options={{
            minimap: { enabled: false },
            fontSize: 13,
            lineNumbers: 'on',
            scrollBeyondLastLine: false,
            automaticLayout: true,
            tabSize: 2,
            readOnly,
            padding: { top: 8 },
          }}
        />
      </div>

      {/* Output panel */}
      {(output || error) && (
        <div className="border-t border-gray-700">
          <div className="px-3 py-1.5 bg-gray-800 flex items-center justify-between">
            <span className="text-xs font-medium text-gray-400">Output</span>
            {exitCode !== null && (
              <span className={`text-xs ${exitCode === 0 ? 'text-green-400' : 'text-red-400'}`}>
                Exit: {exitCode}
              </span>
            )}
          </div>
          <pre className="px-3 py-2 text-sm font-mono max-h-[150px] overflow-auto">
            {error && <span role="alert" dir="auto" className="text-red-400">{error}</span>}
            {output && <span className="text-green-300">{output}</span>}
          </pre>
          {expectedOutput && output.trim() === expectedOutput.trim() && (
            <div className="px-3 py-2 bg-green-900/30 border-t border-green-800">
              <span className="text-green-400 text-xs font-medium">✅ Output matches expected result!</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
