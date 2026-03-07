import React, { useState } from 'react';
import { toast } from 'react-hot-toast';
import { apiClient } from '../../services/api';
import {
  ClipboardDocumentIcon,
  ArrowPathIcon,
  MegaphoneIcon,
  LightBulbIcon,
  BeakerIcon,
} from '@heroicons/react/24/outline';

interface AdCopyGeneratorProps {
  tool: any;
  isProcessing: boolean;
  setIsProcessing: (value: boolean) => void;
}

const platforms = [
  { value: 'google', label: '🔍 Google Ads', desc: '3 headlines + 2 descriptions' },
  { value: 'facebook', label: '📘 Facebook Ads', desc: 'Primary text + headline + CTA' },
  { value: 'instagram', label: '📸 Instagram Ads', desc: 'Caption + hashtags + CTA' },
  { value: 'linkedin', label: '💼 LinkedIn Ads', desc: 'Intro + headline + description' },
  { value: 'tiktok', label: '🎵 TikTok Ads', desc: 'Hook + body copy + CTA' },
];

const tones = [
  { value: 'persuasive', label: 'Persuasive' },
  { value: 'urgent', label: 'Urgent' },
  { value: 'friendly', label: 'Friendly' },
  { value: 'professional', label: 'Professional' },
  { value: 'playful', label: 'Playful' },
  { value: 'bold', label: 'Bold' },
];

interface Variation {
  variation_name: string;
  headlines: string[];
  descriptions: string[];
  cta: string;
  display_url_path?: string;
  strategy_note: string;
}

interface AdResult {
  platform: string;
  variations: Variation[];
  targeting_suggestions: string[];
  a_b_testing_tips: string[];
  estimated_quality_score: string;
}

const AdCopyGenerator: React.FC<AdCopyGeneratorProps> = ({ tool, isProcessing, setIsProcessing }) => {
  const [product, setProduct] = useState('');
  const [platform, setPlatform] = useState('google');
  const [targetAudience, setTargetAudience] = useState('');
  const [usp, setUsp] = useState('');
  const [tone, setTone] = useState('persuasive');
  const [numVariations, setNumVariations] = useState(3);
  const [result, setResult] = useState<AdResult | null>(null);

  const handleGenerate = async () => {
    if (!product.trim()) return toast.error('Please describe your product or service');
    setIsProcessing(true);
    try {
      const response = await apiClient.post<{ result: AdResult; processing_time: number }>(
        '/tools/ad-copy-generator/',
        { product_or_service: product, platform, target_audience: targetAudience, unique_selling_points: usp, tone, num_variations: numVariations }
      );
      setResult(response.result);
      toast.success(`${numVariations} ad variations generated in ${response.processing_time?.toFixed(1)}s!`);
    } catch (error: any) {
      toast.error(error.response?.data?.error || 'Failed to generate ad copy');
    } finally {
      setIsProcessing(false);
    }
  };

  const copyVariation = (v: Variation) => {
    const text = [
      v.variation_name,
      v.headlines?.length ? `Headlines:\n${v.headlines.map((h, i) => `  ${i+1}. ${h}`).join('\n')}` : '',
      v.descriptions?.length ? `Descriptions:\n${v.descriptions.map((d, i) => `  ${i+1}. ${d}`).join('\n')}` : '',
      v.cta ? `CTA: ${v.cta}` : '',
    ].filter(Boolean).join('\n\n');
    navigator.clipboard.writeText(text);
    toast.success('Variation copied!');
  };

  const platformEmoji = platforms.find(p => p.value === platform)?.label?.split(' ')[0] || '🔍';

  return (
    <div className="space-y-6">
      {/* Input */}
      <div className="space-y-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Product or Service *</label>
          <textarea
            value={product}
            onChange={(e) => setProduct(e.target.value)}
            placeholder="e.g., Montlify — an AI-powered writing platform with 30+ tools for content creation, SEO, and education"
            className="input w-full h-20 resize-none"
            maxLength={500}
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Platform</label>
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-2">
            {platforms.map(p => (
              <button
                key={p.value}
                onClick={() => setPlatform(p.value)}
                className={`p-3 rounded-lg border text-left transition ${
                  platform === p.value
                    ? 'border-indigo-500 bg-indigo-50 dark:bg-indigo-900/20 ring-2 ring-indigo-500'
                    : 'border-gray-200 dark:border-gray-700 hover:border-gray-300 dark:hover:border-gray-600'
                }`}
              >
                <p className="font-medium text-sm text-gray-900 dark:text-white">{p.label}</p>
                <p className="text-xs text-gray-500 mt-0.5">{p.desc}</p>
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Target Audience <span className="text-gray-400">(optional)</span>
            </label>
            <input
              type="text"
              value={targetAudience}
              onChange={(e) => setTargetAudience(e.target.value)}
              placeholder="e.g., freelance writers aged 25-40"
              className="input w-full"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Unique Selling Points <span className="text-gray-400">(optional)</span>
            </label>
            <input
              type="text"
              value={usp}
              onChange={(e) => setUsp(e.target.value)}
              placeholder="e.g., free tier, 30+ tools, no signup to try"
              className="input w-full"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Tone</label>
            <select value={tone} onChange={(e) => setTone(e.target.value)} className="input w-full">
              {tones.map(t => <option key={t.value} value={t.value}>{t.value.charAt(0).toUpperCase() + t.value.slice(1)}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Variations</label>
            <select value={numVariations} onChange={(e) => setNumVariations(parseInt(e.target.value))} className="input w-full">
              {[1,2,3,4,5].map(n => <option key={n} value={n}>{n} variation{n > 1 ? 's' : ''}</option>)}
            </select>
          </div>
        </div>

        <button
          onClick={handleGenerate}
          disabled={isProcessing || !product.trim()}
          className="btn btn-primary w-full flex items-center justify-center gap-2"
        >
          {isProcessing ? (
            <><ArrowPathIcon className="h-5 w-5 animate-spin" /> Generating Ad Copy...</>
          ) : (
            <><MegaphoneIcon className="h-5 w-5" /> Generate Ad Copy</>
          )}
        </button>
      </div>

      {/* Output */}
      {result && (
        <div className="space-y-5 border-t border-gray-200 dark:border-gray-700 pt-6">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
            {platformEmoji} {result.platform?.charAt(0).toUpperCase()}{result.platform?.slice(1)} Ad Variations
          </h3>

          {/* Variations */}
          <div className="space-y-4">
            {result.variations.map((v, idx) => (
              <div key={idx} className="bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg p-5">
                <div className="flex items-start justify-between mb-3">
                  <h4 className="font-semibold text-gray-900 dark:text-white">{v.variation_name || `Variation ${idx + 1}`}</h4>
                  <button onClick={() => copyVariation(v)} className="text-gray-400 hover:text-gray-600 dark:hover:text-gray-300" title="Copy variation">
                    <ClipboardDocumentIcon className="h-4 w-4" />
                  </button>
                </div>

                {v.headlines?.length > 0 && (
                  <div className="mb-3">
                    <p className="text-xs font-semibold text-gray-500 uppercase mb-1">Headlines</p>
                    <div className="space-y-1">
                      {v.headlines.map((h, i) => (
                        <p key={i} className="text-indigo-700 dark:text-indigo-300 font-medium">{h}</p>
                      ))}
                    </div>
                  </div>
                )}

                {v.descriptions?.length > 0 && (
                  <div className="mb-3">
                    <p className="text-xs font-semibold text-gray-500 uppercase mb-1">Descriptions</p>
                    {v.descriptions.map((d, i) => (
                      <p key={i} className="text-gray-700 dark:text-gray-300 text-sm">{d}</p>
                    ))}
                  </div>
                )}

                {v.cta && (
                  <p className="text-sm"><span className="font-semibold text-gray-500">CTA:</span> <span className="text-green-600 dark:text-green-400 font-medium">{v.cta}</span></p>
                )}

                {v.strategy_note && (
                  <div className="mt-3 pt-3 border-t border-gray-100 dark:border-gray-700">
                    <p className="text-xs text-gray-500 flex items-start gap-1">
                      <LightBulbIcon className="h-3.5 w-3.5 mt-0.5 shrink-0" /> {v.strategy_note}
                    </p>
                  </div>
                )}
              </div>
            ))}
          </div>

          {/* Tips */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {result.targeting_suggestions?.length > 0 && (
              <div className="bg-blue-50 dark:bg-blue-900/20 rounded-lg p-4">
                <h4 className="text-sm font-semibold text-blue-700 dark:text-blue-300 mb-2">🎯 Targeting Suggestions</h4>
                <ul className="space-y-1">
                  {result.targeting_suggestions.map((s, i) => (
                    <li key={i} className="text-sm text-blue-800 dark:text-blue-200">• {s}</li>
                  ))}
                </ul>
              </div>
            )}
            {result.a_b_testing_tips?.length > 0 && (
              <div className="bg-purple-50 dark:bg-purple-900/20 rounded-lg p-4">
                <h4 className="text-sm font-semibold text-purple-700 dark:text-purple-300 mb-2 flex items-center gap-1">
                  <BeakerIcon className="h-4 w-4" /> A/B Testing Tips
                </h4>
                <ul className="space-y-1">
                  {result.a_b_testing_tips.map((t, i) => (
                    <li key={i} className="text-sm text-purple-800 dark:text-purple-200">• {t}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default AdCopyGenerator;
