// Reusable route fallback for lightweight feature pages.

import Layout from '../components/Layout'

function Stub({ title, body }: { title: string; body?: string }) {
  return (
    <Layout>
      <h1>{title}</h1>
      <div className="card">
        <p className="muted">{body || 'This feature is ready to connect to your production data source. The demo keeps it lightweight so the whole app runs free locally.'}</p>
      </div>
    </Layout>
  )
}

export function Dashboard()       { return <Stub title="Dashboard" body="A compact overview of your account. Live charts land when you connect a real WhatsApp number." /> }
export function Inbox()           { return <Stub title="Agent Inbox" body="Unified WhatsApp + Instagram inbox. Canned replies, internal notes, labels, AI suggestions all plug in here." /> }
export function FlowBuilder()     { return <Stub title="Flow Builder" body="Drag-and-drop conversational flows. Condition, variable, API-call, delay, A/B test and analytics nodes are already in the backend (see flow_nodes_ext.py)." /> }
export function Contacts()        { return <Stub title="Contacts" /> }
export function Settings()        { return <Stub title="Settings" body="Business profile, business hours, API keys, webhooks, 2FA, IP allow-list." /> }
export function Pipeline()        { return <Stub title="Pipeline" body="Kanban view of deals driven by pipeline_deals collection." /> }
export function Templates()       { return <Stub title="Templates / Broadcasts" body="Submit templates to Meta, track approval, schedule broadcasts with the queue + rate limiter." /> }
export function Sandbox()         { return <Stub title="Sandbox" body="Exercise the bot without burning real Meta credits." /> }
export function Campaigns()       { return <Stub title="Drip Campaigns" /> }
export function Agency()          { return <Stub title="Agency" body="Manage multiple client accounts from one dashboard. White-label per client." /> }
export function CSAT()            { return <Stub title="CSAT" body="Customer satisfaction surveys + generated shareable badge." /> }
export function Integrations()    { return <Stub title="Integrations" body="Shopify, WooCommerce, Google Sheets, Google Calendar, Zoho, Instagram DM, Typeform — available through the backend integration modules." /> }
export function LeadScorer()      { return <Stub title="Lead Scorer" /> }
export function TemplateLibrary() { return <Stub title="Template Library" /> }
