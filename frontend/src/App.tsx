import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Layout } from './components/Layout';
import { CommandCenter } from './pages/CommandCenter';
import { ModelIntelligence } from './pages/ModelIntelligence';
import { EvaluationLab } from './pages/EvaluationLab';
import { MigrationApproval } from './pages/MigrationApproval';
import { Playground } from './pages/Playground';
import { ActivityLog } from './pages/ActivityLog';
import { Settings } from './pages/Settings';

export const App: React.FC = () => {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Layout />}>
          <Route index element={<CommandCenter />} />
          <Route path="models" element={<ModelIntelligence />} />
          <Route path="evaluations" element={<EvaluationLab />} />
          <Route path="proposals" element={<MigrationApproval />} />
          <Route path="playground" element={<Playground />} />
          <Route path="activity" element={<ActivityLog />} />
          <Route path="settings" element={<Settings />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
};

export default App;
