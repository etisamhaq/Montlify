import React from 'react';
import { Link } from 'react-router-dom';
import { 
  PencilSquareIcon, 
  DocumentTextIcon, 
  AcademicCapIcon,
  SparklesIcon,
  LanguageIcon,
  ChartBarIcon,
  CheckBadgeIcon,
  MagnifyingGlassIcon,
  LockClosedIcon,
  VideoCameraIcon,
  CalendarIcon,
  BookOpenIcon,
  DocumentIcon,
  RectangleStackIcon,
  CubeIcon,
  ListBulletIcon,
  ShieldCheckIcon,
  ClipboardDocumentListIcon,
  KeyIcon,
  HashtagIcon,
  DocumentDuplicateIcon,
  CheckCircleIcon,
  FaceSmileIcon
} from '@heroicons/react/24/outline';
import { useAuthStore } from '../store/authStore';

interface Tool {
  id: string;
  name: string;
  slug: string;
  description: string;
  category: string;
  icon: string;
  is_premium: boolean;
  is_implemented: boolean;
  usage_count: number;
  external_url?: string;
}

interface ToolCardProps {
  tool: Tool;
}

const iconMap: { [key: string]: React.ComponentType<any> } = {
  'pencil-square': PencilSquareIcon,
  'document-text': DocumentTextIcon,
  'academic-cap': AcademicCapIcon,
  'sparkles': SparklesIcon,
  'language': LanguageIcon,
  'chart-bar': ChartBarIcon,
  'check-badge': CheckBadgeIcon,
  'magnifying-glass': MagnifyingGlassIcon,
  'video-camera': VideoCameraIcon,
  'calendar': CalendarIcon,
  // Map icon names from backend (CamelCase)
  'BookOpenIcon': BookOpenIcon,
  'DocumentIcon': DocumentIcon,
  'RectangleStackIcon': RectangleStackIcon,
  'CubeIcon': CubeIcon,
  'ListBulletIcon': ListBulletIcon,
  'ShieldCheckIcon': ShieldCheckIcon,
  'ClipboardDocumentListIcon': ClipboardDocumentListIcon,
  'KeyIcon': KeyIcon,
  'HashtagIcon': HashtagIcon,
  'DocumentDuplicateIcon': DocumentDuplicateIcon,
  'CheckCircleIcon': CheckCircleIcon,
  'FaceSmileIcon': FaceSmileIcon,
  'DocumentTextIcon': DocumentTextIcon,
  'AcademicCapIcon': AcademicCapIcon,
  'SparklesIcon': SparklesIcon,
  'LanguageIcon': LanguageIcon,
  'MagnifyingGlassIcon': MagnifyingGlassIcon,
};

const ToolCard: React.FC<ToolCardProps> = ({ tool }) => {
  const { user } = useAuthStore();
  const Icon = iconMap[tool.icon] || SparklesIcon;
  
  // Temporarily allow all tools for free users
  const canUseTool = true; // !tool.is_premium || user?.is_pro;

  return (
    <div className="card h-full flex flex-col">
      <div className="flex items-start justify-between mb-4">
        <div className="p-3 bg-primary-100 dark:bg-primary-900 rounded-lg">
          <Icon className="h-6 w-6 text-primary-600 dark:text-primary-400" />
        </div>
        <div className="flex gap-2">
          {!tool.is_implemented && (
            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-800 dark:bg-gray-800 dark:text-gray-200">
              Coming Soon
            </span>
          )}
          {/* Temporarily hide premium badge - all tools are free
          {tool.is_premium && (
            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200">
              Pro
            </span>
          )} */}
        </div>
      </div>
      
      <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">
        {tool.name}
      </h3>
      
      <p className="text-sm text-gray-600 dark:text-gray-400 mb-4 flex-grow">
        {tool.description}
      </p>
      
      <div className="mt-auto">
        <div className="text-xs text-gray-500 dark:text-gray-400 mb-3">
          Used {tool.usage_count.toLocaleString()} times
        </div>
        
        {!tool.is_implemented ? (
          <button
            disabled
            className="btn btn-secondary w-full opacity-75 cursor-not-allowed"
          >
            Coming Soon
          </button>
        ) : canUseTool ? (
          tool.external_url ? (
            <a
              href={tool.external_url}
              target="_blank"
              rel="noopener noreferrer"
              className="btn btn-primary w-full text-center"
            >
              Use Tool
            </a>
          ) : (
            <Link
              to={`/tools/${tool.slug}`}
              className="btn btn-primary w-full text-center"
            >
              Use Tool
            </Link>
          )
        ) : (
          <div className="relative">
            <button
              disabled
              className="btn btn-secondary w-full opacity-75"
            >
              <LockClosedIcon className="h-4 w-4 mr-2" />
              Pro Only
            </button>
            <Link
              to="/pricing"
              className="absolute inset-0 flex items-center justify-center bg-gray-900 bg-opacity-75 text-white rounded-lg opacity-0 hover:opacity-100 transition-opacity duration-200"
            >
              <span className="text-sm font-medium">Upgrade to Pro</span>
            </Link>
          </div>
        )}
      </div>
    </div>
  );
};

export default ToolCard;