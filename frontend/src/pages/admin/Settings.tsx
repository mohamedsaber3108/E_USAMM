import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import {
  Settings as SettingsIcon,
  Save,
  Globe,
  Cpu,
  Shield,
  Palette,
  Database,
  Mail,
  Zap,
  RefreshCw,
} from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import client from '@/api/client';
import SEO from '@/components/SEO';

// ─── Types ──────────────────────────────────────────────────────────────────

interface PlatformSettings {
  site_name: string;
  site_description: string;
  support_email: string;
  allow_registration: boolean;
  require_email_verification: boolean;
  max_upload_size_mb: number;
  session_timeout_minutes: number;
  enable_ai_features: boolean;
  ai_model: string;
  enable_gamification: boolean;
  enable_certificates: boolean;
  enable_social_auth: boolean;
  maintenance_mode: boolean;
  analytics_enabled: boolean;
}

// ─── Main Component ─────────────────────────────────────────────────────────

export default function SettingsManagement() {
  const queryClient = useQueryClient();
  const [hasChanges, setHasChanges] = useState(false);

  // Fetch settings
  const { data: settings, isLoading } = useQuery({
    queryKey: ['admin-settings'],
    queryFn: async () => {
      try {
        const res = await client.get('/admin/settings/');
        return res.data;
      } catch (error) {
        console.error('Failed to fetch settings:', error);
        return {
          site_name: 'E-USAM',
          site_description: 'Educational Platform',
          support_email: 'support@eusam.com',
          allow_registration: true,
          require_email_verification: false,
          max_upload_size_mb: 10,
          session_timeout_minutes: 60,
          enable_ai_features: true,
          ai_model: 'nova-lite',
          enable_gamification: true,
          enable_certificates: true,
          enable_social_auth: false,
          maintenance_mode: false,
          analytics_enabled: true,
        };
      }
    },
  });

  const [formData, setFormData] = useState<PlatformSettings>(
    settings || {
      site_name: '',
      site_description: '',
      support_email: '',
      allow_registration: true,
      require_email_verification: false,
      max_upload_size_mb: 10,
      session_timeout_minutes: 60,
      enable_ai_features: true,
      ai_model: 'nova-lite',
      enable_gamification: true,
      enable_certificates: true,
      enable_social_auth: false,
      maintenance_mode: false,
      analytics_enabled: true,
    }
  );

  // Update when settings load
  useState(() => {
    if (settings) {
      setFormData(settings);
    }
  });

  // Save settings
  const saveMutation = useMutation({
    mutationFn: async (data: PlatformSettings) => {
      await client.patch('/admin/settings/', data);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-settings'] });
      setHasChanges(false);
    },
  });

  const handleChange = (key: keyof PlatformSettings, value: any) => {
    setFormData((prev) => ({ ...prev, [key]: value }));
    setHasChanges(true);
  };

  return (
    <div className="container mx-auto px-4 py-8 max-w-6xl">
      <SEO title="Platform Settings" description="Configure platform settings" />

      {/* Header */}
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="mb-8">
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-gradient-to-br from-indigo-400 to-purple-600 shadow-lg">
              <SettingsIcon className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-gray-800">Platform Settings</h1>
              <p className="text-sm text-blue-600 mt-0.5">Configure platform behavior and features</p>
            </div>
          </div>
          <button
            onClick={() => saveMutation.mutate(formData)}
            disabled={!hasChanges || saveMutation.isPending}
            className="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-blue-500 to-indigo-600 text-white rounded-xl hover:shadow-lg text-sm font-medium transition-all disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <Save className="w-4 h-4" /> {saveMutation.isPending ? 'Saving...' : 'Save Changes'}
          </button>
        </div>
      </motion.div>

      {isLoading ? (
        <div className="animate-pulse space-y-6">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="bg-white rounded-xl border border-blue-100 p-6 shadow-md">
              <div className="h-4 bg-gray-200 rounded w-1/4 mb-4" />
              <div className="space-y-3">
                <div className="h-3 bg-gray-200 rounded w-full" />
                <div className="h-3 bg-gray-200 rounded w-3/4" />
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="space-y-6">
          {/* General Settings */}
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
            <Card className="border-blue-100 shadow-md bg-white">
              <CardHeader>
                <CardTitle className="text-lg font-semibold text-gray-800 flex items-center gap-2">
                  <Globe className="w-5 h-5 text-blue-600" />
                  General Settings
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Site Name</label>
                  <input
                    type="text"
                    value={formData.site_name}
                    onChange={(e) => handleChange('site_name', e.target.value)}
                    className="w-full px-4 py-2.5 border border-blue-200 rounded-xl bg-gray-50 text-sm focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Site Description</label>
                  <textarea
                    value={formData.site_description}
                    onChange={(e) => handleChange('site_description', e.target.value)}
                    rows={3}
                    className="w-full px-4 py-2.5 border border-blue-200 rounded-xl bg-gray-50 text-sm focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Support Email</label>
                  <input
                    type="email"
                    value={formData.support_email}
                    onChange={(e) => handleChange('support_email', e.target.value)}
                    className="w-full px-4 py-2.5 border border-blue-200 rounded-xl bg-gray-50 text-sm focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                  />
                </div>
              </CardContent>
            </Card>
          </motion.div>

          {/* AI & Features */}
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0, transition: { delay: 0.1 } }}>
            <Card className="border-blue-100 shadow-md bg-white">
              <CardHeader>
                <CardTitle className="text-lg font-semibold text-gray-800 flex items-center gap-2">
                  <Cpu className="w-5 h-5 text-purple-600" />
                  AI & Features
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center justify-between">
                  <div>
                    <label className="block text-sm font-medium text-gray-700">Enable AI Features</label>
                    <p className="text-xs text-gray-500 mt-1">AI-powered content generation and recommendations</p>
                  </div>
                  <button
                    onClick={() => handleChange('enable_ai_features', !formData.enable_ai_features)}
                    className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                      formData.enable_ai_features ? 'bg-blue-600' : 'bg-gray-300'
                    }`}
                  >
                    <span
                      className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                        formData.enable_ai_features ? 'translate-x-6' : 'translate-x-1'
                      }`}
                    />
                  </button>
                </div>
                {formData.enable_ai_features && (
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">AI Model</label>
                    <select
                      value={formData.ai_model}
                      onChange={(e) => handleChange('ai_model', e.target.value)}
                      className="w-full px-4 py-2.5 border border-blue-200 rounded-xl bg-white text-sm focus:ring-2 focus:ring-blue-500/20"
                    >
                      <option value="nova-lite">AWS Nova Lite (Fast, Cost-Effective)</option>
                      <option value="deepseek-v3">DeepSeek v3.2 (Balanced)</option>
                      <option value="llama4-maverick">Llama4 Maverick (Advanced)</option>
                    </select>
                  </div>
                )}
                <div className="flex items-center justify-between">
                  <div>
                    <label className="block text-sm font-medium text-gray-700">Gamification</label>
                    <p className="text-xs text-gray-500 mt-1">XP, badges, and leaderboards</p>
                  </div>
                  <button
                    onClick={() => handleChange('enable_gamification', !formData.enable_gamification)}
                    className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                      formData.enable_gamification ? 'bg-blue-600' : 'bg-gray-300'
                    }`}
                  >
                    <span
                      className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                        formData.enable_gamification ? 'translate-x-6' : 'translate-x-1'
                      }`}
                    />
                  </button>
                </div>
                <div className="flex items-center justify-between">
                  <div>
                    <label className="block text-sm font-medium text-gray-700">Certificates</label>
                    <p className="text-xs text-gray-500 mt-1">Issue course completion certificates</p>
                  </div>
                  <button
                    onClick={() => handleChange('enable_certificates', !formData.enable_certificates)}
                    className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                      formData.enable_certificates ? 'bg-blue-600' : 'bg-gray-300'
                    }`}
                  >
                    <span
                      className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                        formData.enable_certificates ? 'translate-x-6' : 'translate-x-1'
                      }`}
                    />
                  </button>
                </div>
              </CardContent>
            </Card>
          </motion.div>

          {/* Security & Access */}
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0, transition: { delay: 0.2 } }}>
            <Card className="border-blue-100 shadow-md bg-white">
              <CardHeader>
                <CardTitle className="text-lg font-semibold text-gray-800 flex items-center gap-2">
                  <Shield className="w-5 h-5 text-green-600" />
                  Security & Access
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center justify-between">
                  <div>
                    <label className="block text-sm font-medium text-gray-700">Allow Registration</label>
                    <p className="text-xs text-gray-500 mt-1">Let new users sign up</p>
                  </div>
                  <button
                    onClick={() => handleChange('allow_registration', !formData.allow_registration)}
                    className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                      formData.allow_registration ? 'bg-blue-600' : 'bg-gray-300'
                    }`}
                  >
                    <span
                      className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                        formData.allow_registration ? 'translate-x-6' : 'translate-x-1'
                      }`}
                    />
                  </button>
                </div>
                <div className="flex items-center justify-between">
                  <div>
                    <label className="block text-sm font-medium text-gray-700">Email Verification</label>
                    <p className="text-xs text-gray-500 mt-1">Require email verification for new accounts</p>
                  </div>
                  <button
                    onClick={() => handleChange('require_email_verification', !formData.require_email_verification)}
                    className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                      formData.require_email_verification ? 'bg-blue-600' : 'bg-gray-300'
                    }`}
                  >
                    <span
                      className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                        formData.require_email_verification ? 'translate-x-6' : 'translate-x-1'
                      }`}
                    />
                  </button>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Session Timeout (minutes)</label>
                  <input
                    type="number"
                    value={formData.session_timeout_minutes}
                    onChange={(e) => handleChange('session_timeout_minutes', parseInt(e.target.value))}
                    className="w-full px-4 py-2.5 border border-blue-200 rounded-xl bg-gray-50 text-sm focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                  />
                </div>
              </CardContent>
            </Card>
          </motion.div>

          {/* System */}
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0, transition: { delay: 0.3 } }}>
            <Card className="border-blue-100 shadow-md bg-white">
              <CardHeader>
                <CardTitle className="text-lg font-semibold text-gray-800 flex items-center gap-2">
                  <Database className="w-5 h-5 text-cyan-600" />
                  System Settings
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Max Upload Size (MB)</label>
                  <input
                    type="number"
                    value={formData.max_upload_size_mb}
                    onChange={(e) => handleChange('max_upload_size_mb', parseInt(e.target.value))}
                    className="w-full px-4 py-2.5 border border-blue-200 rounded-xl bg-gray-50 text-sm focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                  />
                </div>
                <div className="flex items-center justify-between">
                  <div>
                    <label className="block text-sm font-medium text-gray-700">Analytics</label>
                    <p className="text-xs text-gray-500 mt-1">Track platform usage and metrics</p>
                  </div>
                  <button
                    onClick={() => handleChange('analytics_enabled', !formData.analytics_enabled)}
                    className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                      formData.analytics_enabled ? 'bg-blue-600' : 'bg-gray-300'
                    }`}
                  >
                    <span
                      className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                        formData.analytics_enabled ? 'translate-x-6' : 'translate-x-1'
                      }`}
                    />
                  </button>
                </div>
                <div className="flex items-center justify-between">
                  <div>
                    <label className="block text-sm font-medium text-red-700">Maintenance Mode</label>
                    <p className="text-xs text-red-500 mt-1">Disable platform access for maintenance</p>
                  </div>
                  <button
                    onClick={() => handleChange('maintenance_mode', !formData.maintenance_mode)}
                    className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                      formData.maintenance_mode ? 'bg-red-600' : 'bg-gray-300'
                    }`}
                  >
                    <span
                      className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                        formData.maintenance_mode ? 'translate-x-6' : 'translate-x-1'
                      }`}
                    />
                  </button>
                </div>
              </CardContent>
            </Card>
          </motion.div>
        </div>
      )}
    </div>
  );
}
