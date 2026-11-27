import React from 'react';
import { vi } from 'vitest';
import '@testing-library/jest-dom/vitest';

if (typeof Element !== 'undefined' && !Element.prototype.scrollIntoView) {
  Element.prototype.scrollIntoView = vi.fn();
}

// Explicit named icon stubs avoid crawling 1,500+ barrel modules in lucide-react during unit tests
const ICON_NAMES = [
  'Activity', 'AlertCircle', 'AlertTriangle', 'ArrowDown', 'ArrowDownRight',
  'ArrowLeftRight', 'ArrowRightLeft', 'ArrowUp', 'ArrowUpDown', 'ArrowUpRight',
  'Award', 'BarChart2', 'BarChart3', 'Bell', 'Bookmark', 'Bot', 'Boxes',
  'BrainCircuit', 'Building2', 'Calculator', 'Calendar', 'Check', 'CheckCircle2',
  'ChevronDown', 'ChevronLeft', 'ChevronRight', 'ChevronUp', 'Clock', 'Code2',
  'Coins', 'Compass', 'Copy', 'Database', 'DollarSign', 'Download', 'ExternalLink',
  'FileSpreadsheet', 'FileText', 'FileUp', 'Filter', 'Flame', 'GitCompare',
  'Globe', 'Globe2', 'GraduationCap', 'Grid', 'HardDrive', 'Hash', 'Info',
  'KeyRound', 'Layers', 'LayoutDashboard', 'Lock', 'LogOut', 'Map', 'MessageSquare',
  'Move', 'Package', 'Pause', 'Percent', 'PieChart', 'Play', 'Plus', 'Printer',
  'RefreshCw', 'RotateCcw', 'Scale', 'Search', 'Send', 'Server', 'Share2',
  'Shield', 'ShieldAlert', 'ShieldCheck', 'SlidersHorizontal', 'Sparkles', 'Star',
  'Terminal', 'Trash2', 'TrendingDown', 'TrendingUp', 'UploadCloud', 'User',
  'UserPlus', 'Users', 'Wheat', 'X', 'XCircle', 'Zap', 'ZoomIn', 'ZoomOut',
];

vi.mock('lucide-react', () => {
  const icons = {};
  for (const name of ICON_NAMES) {
    icons[name] = function MockIcon(props) {
      return React.createElement('svg', {
        'data-testid': `icon-${name}`,
        width: props?.size || 16,
        height: props?.size || 16,
      });
    };
  }
  return icons;
});
