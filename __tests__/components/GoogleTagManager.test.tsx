import React from 'react'
import { renderToString } from 'react-dom/server'
import { GoogleTagManagerNoScript } from '../../src/components/google-tag-manager'
import { GTM_ID } from '../../src/lib/analytics.config'

// React suppresses <noscript> children in client-side renders (jsdom).
// We use server-side renderToString to verify the noscript markup.

describe('GoogleTagManagerNoScript component', () => {
  const html = renderToString(<GoogleTagManagerNoScript />)

  it('never carries the template container (GTM-TQ5H8HPR belongs to Free For Charity)', () => {
    expect(GTM_ID).not.toBe('GTM-TQ5H8HPR')
    expect(GTM_ID.trim() === '' || /^GTM-[A-Z0-9]+$/.test(GTM_ID.trim())).toBe(true)
  })

  if (GTM_ID.trim() === '') {
    it('renders nothing while no container is provisioned', () => {
      expect(html).toBe('')
    })
  } else {
    it('renders a hidden, titled iframe pointing to the configured container', () => {
      expect(html).toContain('<noscript>')
      expect(html).toContain(`googletagmanager.com/ns.html?id=${GTM_ID}`)
      expect(html).toContain('height="0"')
      expect(html).toContain('title="Google Tag Manager"')
    })
  }
})
