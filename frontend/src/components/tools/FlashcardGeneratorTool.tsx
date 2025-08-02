import React from 'react';

interface FlashcardGeneratorToolProps {
  tool: any;
  isProcessing: boolean;
  setIsProcessing: (value: boolean) => void;
}

const FlashcardGeneratorTool: React.FC<FlashcardGeneratorToolProps> = ({ tool }) => {
  return (
    <div className="card">
      <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-4">
        {tool.name}
      </h1>
      <p className="text-gray-600 dark:text-gray-400 mb-8">
        {tool.description}
      </p>
      <div className="bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800 rounded-lg p-4">
        <p className="text-yellow-800 dark:text-yellow-200">
          This tool is currently being implemented. Please check back soon\!
        </p>
      </div>
    </div>
  );
};

export default FlashcardGeneratorTool;
