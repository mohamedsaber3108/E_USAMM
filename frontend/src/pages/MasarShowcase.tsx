/**
 * Masar Character Showcase Page
 *
 * Interactive demo of Masar's full capabilities:
 * - All expressions
 * - All poses
 * - Animation controls
 * - Use cases across platform
 */

import { useState } from 'react';
import { motion } from 'framer-motion';
import { MasarCharacterFull, MasarExpression, MasarPose } from '@/components/MasarCharacterFull';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import SEO from '@/components/SEO';
import { Sparkles, Play, Pause } from 'lucide-react';

const expressions: MasarExpression[] = [
  'idle',
  'happy',
  'excited',
  'thinking',
  'waving',
  'celebrating',
  'surprised',
  'confused',
  'empathetic',
  'proud',
  'concerned',
  'teaching',
  'encouraging',
];

const poses: MasarPose[] = [
  'standing',
  'jumping',
  'walking',
  'sitting',
  'pointing',
  'presenting',
  'waving',
  'celebrating',
  'thinking',
  'running',
];

const useCases = [
  {
    title: 'Welcome & Onboarding',
    expression: 'waving' as MasarExpression,
    pose: 'waving' as MasarPose,
    description: 'Greets new users with friendly wave animation',
  },
  {
    title: 'Teaching & Guidance',
    expression: 'teaching' as MasarExpression,
    pose: 'presenting' as MasarPose,
    description: 'Presents course content and explains concepts',
  },
  {
    title: 'Achievements & Success',
    expression: 'celebrating' as MasarExpression,
    pose: 'celebrating' as MasarPose,
    description: 'Celebrates when users complete courses or earn badges',
  },
  {
    title: 'Thinking & Processing',
    expression: 'thinking' as MasarExpression,
    pose: 'thinking' as MasarPose,
    description: 'Shows AI is analyzing and generating responses',
  },
  {
    title: 'Encouragement',
    expression: 'encouraging' as MasarExpression,
    pose: 'pointing' as MasarPose,
    description: 'Motivates users to keep learning and try new challenges',
  },
  {
    title: 'Empathy & Support',
    expression: 'empathetic' as MasarExpression,
    pose: 'standing' as MasarPose,
    description: 'Shows understanding when users face difficulties',
  },
];

export default function MasarShowcase() {
  const [selectedExpression, setSelectedExpression] = useState<MasarExpression>('happy');
  const [selectedPose, setSelectedPose] = useState<MasarPose>('standing');
  const [animated, setAnimated] = useState(true);
  const [size, setSize] = useState(200);

  return (
    <div className="min-h-screen bg-gradient-to-br from-teal-50 via-white to-cyan-50 dark:from-gray-900 dark:via-gray-900 dark:to-gray-800 py-12 px-4">
      <SEO
        title="Meet Masar - Your AI Learning Companion"
        description="Discover Masar, E-USAM's AI learning companion with expressive animations and personality"
        url="/masar"
      />

      <div className="container mx-auto max-w-6xl">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-center mb-12"
        >
          <div className="inline-flex items-center gap-2 px-4 py-2 bg-teal-100 dark:bg-teal-900/30 rounded-full mb-4">
            <Sparkles className="w-4 h-4 text-teal-600 dark:text-teal-400" />
            <span className="text-sm font-medium text-teal-700 dark:text-teal-300">Meet Your Learning Companion</span>
          </div>
          <h1 className="text-4xl md:text-5xl font-bold text-gray-900 dark:text-white mb-4">
            مسار - Masar
          </h1>
          <p className="text-lg text-gray-600 dark:text-gray-300 max-w-2xl mx-auto">
            Your friendly AI learning companion with personality, expressions, and gestures to guide you through your learning journey
          </p>
        </motion.div>

        {/* Main Character Display */}
        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 0.2 }}
        >
          <Card className="mb-8">
            <CardContent className="p-8">
              <div className="flex flex-col items-center">
                <div className="mb-6 p-8 bg-gradient-to-br from-teal-50 to-cyan-50 dark:from-teal-900/20 dark:to-cyan-900/20 rounded-2xl">
                  <MasarCharacterFull
                    size={size}
                    expression={selectedExpression}
                    pose={selectedPose}
                    animated={animated}
                  />
                </div>

                {/* Controls */}
                <div className="flex items-center gap-4 mb-6">
                  <Button
                    variant={animated ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => setAnimated(!animated)}
                    className="gap-2"
                  >
                    {animated ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
                    {animated ? 'Pause' : 'Animate'}
                  </Button>

                  <div className="flex items-center gap-2">
                    <label className="text-sm text-gray-600 dark:text-gray-400">Size:</label>
                    <input
                      type="range"
                      min="150"
                      max="300"
                      value={size}
                      onChange={(e) => setSize(Number(e.target.value))}
                      className="w-32"
                    />
                    <span className="text-sm text-gray-600 dark:text-gray-400">{size}px</span>
                  </div>
                </div>

                <div className="text-center">
                  <p className="text-lg font-semibold text-gray-900 dark:text-white mb-1">
                    Expression: <span className="text-teal-600 dark:text-teal-400">{selectedExpression}</span>
                  </p>
                  <p className="text-lg font-semibold text-gray-900 dark:text-white">
                    Pose: <span className="text-teal-600 dark:text-teal-400">{selectedPose}</span>
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
        </motion.div>

        {/* Expression Selector */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3 }}
        >
          <Card className="mb-8">
            <CardHeader>
              <CardTitle>Expressions</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-3 md:grid-cols-5 lg:grid-cols-7 gap-2">
                {expressions.map((exp) => (
                  <Button
                    key={exp}
                    variant={selectedExpression === exp ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => setSelectedExpression(exp)}
                    className="capitalize"
                  >
                    {exp}
                  </Button>
                ))}
              </div>
            </CardContent>
          </Card>
        </motion.div>

        {/* Pose Selector */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4 }}
        >
          <Card className="mb-8">
            <CardHeader>
              <CardTitle>Poses & Gestures</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-2">
                {poses.map((p) => (
                  <Button
                    key={p}
                    variant={selectedPose === p ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => setSelectedPose(p)}
                    className="capitalize"
                  >
                    {p}
                  </Button>
                ))}
              </div>
            </CardContent>
          </Card>
        </motion.div>

        {/* Use Cases */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.5 }}
        >
          <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-6 text-center">
            Masar Across the Platform
          </h2>
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {useCases.map((useCase, index) => (
              <motion.div
                key={useCase.title}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.6 + index * 0.1 }}
              >
                <Card
                  className="cursor-pointer hover:shadow-lg transition-shadow"
                  onClick={() => {
                    setSelectedExpression(useCase.expression);
                    setSelectedPose(useCase.pose);
                  }}
                >
                  <CardContent className="p-6">
                    <div className="flex justify-center mb-4">
                      <div className="p-4 bg-gradient-to-br from-teal-50 to-cyan-50 dark:from-teal-900/20 dark:to-cyan-900/20 rounded-xl">
                        <MasarCharacterFull
                          size={120}
                          expression={useCase.expression}
                          pose={useCase.pose}
                          animated={true}
                        />
                      </div>
                    </div>
                    <h3 className="font-semibold text-lg text-gray-900 dark:text-white mb-2 text-center">
                      {useCase.title}
                    </h3>
                    <p className="text-sm text-gray-600 dark:text-gray-400 text-center">
                      {useCase.description}
                    </p>
                  </CardContent>
                </Card>
              </motion.div>
            ))}
          </div>
        </motion.div>

        {/* Features */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 1 }}
          className="mt-12"
        >
          <Card className="bg-gradient-to-br from-teal-500 to-cyan-600 border-0 text-white">
            <CardContent className="p-8">
              <h2 className="text-2xl font-bold mb-6 text-center">✨ Masar's Superpowers</h2>
              <div className="grid md:grid-cols-3 gap-6">
                <div className="text-center">
                  <div className="text-4xl mb-3">🎭</div>
                  <h3 className="font-semibold mb-2">13+ Expressions</h3>
                  <p className="text-sm text-teal-50">
                    From happy to thinking, Masar shows real emotions to connect with learners
                  </p>
                </div>
                <div className="text-center">
                  <div className="text-4xl mb-3">💃</div>
                  <h3 className="font-semibold mb-2">10+ Dynamic Poses</h3>
                  <p className="text-sm text-teal-50">
                    Full-body animations including walking, jumping, waving, and celebrating
                  </p>
                </div>
                <div className="text-center">
                  <div className="text-4xl mb-3">🤖</div>
                  <h3 className="font-semibold mb-2">AI-Powered</h3>
                  <p className="text-sm text-teal-50">
                    Intelligent responses, personalized paths, and real-time guidance
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      </div>
    </div>
  );
}
