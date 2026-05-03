import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter, Routes, Route, Navigate, useLocation } from 'react-router-dom'

// Core (Phase 1)
import Login         from './pages/Login'
import Dashboard     from './pages/Dashboard'
import Inbox         from './pages/Inbox'
import FlowBuilder   from './pages/FlowBuilder'
import Contacts      from './pages/Contacts'
import Settings      from './pages/Settings'
import Pipeline      from './pages/Pipeline'
import Sandbox       from './pages/Sandbox'

// Phase 2
import Campaigns     from './pages/Campaigns'
import Agency        from './pages/Agency'
import CSAT          from './pages/CSAT'
import Integrations  from './pages/Integrations'
import LeadScorer    from './pages/LeadScorer'
import TemplateLibrary from './pages/TemplateLibrary'
import Templates     from './pages/Templates'

// Phase 3 — compliance, payments, booking, real analytics, billing
import MetaCompliance from './pages/MetaCompliance'
import Onboarding     from './pages/Onboarding'
import Payments       from './pages/Payments'
import BookingPage    from './pages/Booking'
import RealAnalytics  from './pages/RealAnalytics'
import Subscription   from './pages/Subscription'

// Phase 4 — AI & Power features
import AIAssistant   from './pages/AIAssistant'
import BroadcastPro  from './pages/BroadcastPro'
import SmartInbox    from './pages/SmartInbox'
import Reports       from './pages/Reports'

// Phase 5 — Ultimate features (all versions combined)
import Analytics          from './pages/Analytics'
import Automations        from './pages/Automations'
import RevenueIntelligence from './pages/RevenueIntelligence'

// Public marketing site
import Landing            from './pages/Landing'
import PublicChat         from './pages/PublicChat'

import { getApiKey, setApiKey } from './api/client'
import './index.css'

// Demo mode: protected product routes mint a synthetic dev token only when
// running locally or when explicitly enabled for a hosted demo build.
function RequireAuth({ children }: { children: React.ReactNode }) {
  const location = useLocation()
  if (!getApiKey()) {
    if (import.meta.env.DEV || import.meta.env.VITE_DEMO_MODE === '1') {
      setApiKey('demo-' + Math.random().toString(36).slice(2, 10))
      return <>{children}</>
    }
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }
  return <>{children}</>
}

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="/"           element={<Landing />} />
        <Route path="/login"      element={<Login />} />
        <Route path="/chat/:slug" element={<PublicChat />} />

        {/* Core */}
        <Route path="/dashboard"  element={<RequireAuth><Dashboard /></RequireAuth>} />
        <Route path="/inbox"      element={<RequireAuth><Inbox /></RequireAuth>} />
        <Route path="/pipeline"   element={<RequireAuth><Pipeline /></RequireAuth>} />
        <Route path="/contacts"   element={<RequireAuth><Contacts /></RequireAuth>} />

        {/* Automation */}
        <Route path="/flows"        element={<RequireAuth><FlowBuilder /></RequireAuth>} />
        <Route path="/campaigns"    element={<RequireAuth><Campaigns /></RequireAuth>} />
        <Route path="/automations"  element={<RequireAuth><Automations /></RequireAuth>} />
        <Route path="/templates"    element={<RequireAuth><Templates /></RequireAuth>} />
        <Route path="/booking"      element={<RequireAuth><BookingPage /></RequireAuth>} />

        {/* Growth */}
        <Route path="/lead-scorer"       element={<RequireAuth><LeadScorer /></RequireAuth>} />
        <Route path="/csat"              element={<RequireAuth><CSAT /></RequireAuth>} />
        <Route path="/template-library"  element={<RequireAuth><TemplateLibrary /></RequireAuth>} />

        {/* Compliance & Billing */}
        <Route path="/onboarding"       element={<RequireAuth><Onboarding /></RequireAuth>} />
        <Route path="/meta-compliance"  element={<RequireAuth><MetaCompliance /></RequireAuth>} />
        <Route path="/payments"         element={<RequireAuth><Payments /></RequireAuth>} />
        <Route path="/subscription"     element={<RequireAuth><Subscription /></RequireAuth>} />

        {/* Platform */}
        <Route path="/agency"        element={<RequireAuth><Agency /></RequireAuth>} />
        <Route path="/integrations"  element={<RequireAuth><Integrations /></RequireAuth>} />
        <Route path="/sandbox"       element={<RequireAuth><Sandbox /></RequireAuth>} />
        <Route path="/settings"      element={<RequireAuth><Settings /></RequireAuth>} />

        {/* Analytics */}
        <Route path="/analytics"            element={<RequireAuth><Analytics /></RequireAuth>} />
        <Route path="/real-analytics"       element={<RequireAuth><RealAnalytics /></RequireAuth>} />
        <Route path="/reports"              element={<RequireAuth><Reports /></RequireAuth>} />
        <Route path="/revenue-intelligence" element={<RequireAuth><RevenueIntelligence /></RequireAuth>} />

        {/* AI & Power Features */}
        <Route path="/ai-assistant"  element={<RequireAuth><AIAssistant /></RequireAuth>} />
        <Route path="/broadcast-pro" element={<RequireAuth><BroadcastPro /></RequireAuth>} />
        <Route path="/smart-inbox"   element={<RequireAuth><SmartInbox /></RequireAuth>} />

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  </React.StrictMode>
)
