export async function generateDeviceFingerprint() {
  const parts = []

  parts.push([
    navigator.userAgent, navigator.language,
    navigator.languages?.join(',') || '',
    navigator.platform, screen.width, screen.height,
    screen.colorDepth, screen.pixelDepth,
    new Date().getTimezoneOffset(),
    navigator.hardwareConcurrency || 0,
    navigator.maxTouchPoints || 0,
    navigator.cookieEnabled, navigator.doNotTrack || '',
  ].join('|'))

  try {
    const canvas = document.createElement('canvas')
    canvas.width = 280; canvas.height = 60
    const ctx = canvas.getContext('2d')
    ctx.textBaseline = 'alphabetic'
    ctx.fillStyle = 'rgb(255, 102, 0)'; ctx.fillRect(100, 1, 80, 30)
    ctx.fillStyle = '#069'; ctx.font = '15px "Arial"'
    ctx.fillText('FP Test 🎯', 2, 20)
    ctx.fillStyle = 'rgba(102, 200, 0, 0.7)'; ctx.font = '14px "Times New Roman"'
    ctx.fillText('Device ID', 2, 42)
    ctx.beginPath(); ctx.arc(140, 30, 20, 0, Math.PI * 2)
    ctx.fillStyle = 'rgba(120, 30, 220, 0.5)'; ctx.fill()
    parts.push(canvas.toDataURL())
  } catch { parts.push('canvas-blocked') }

  try {
    const canvas = document.createElement('canvas')
    const gl = canvas.getContext('webgl') || canvas.getContext('experimental-webgl')
    if (gl) {
      const dbg = gl.getExtension('WEBGL_debug_renderer_info')
      if (dbg) parts.push([
        gl.getParameter(dbg.UNMASKED_VENDOR_WEBGL),
        gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL),
      ].join('|'))
      parts.push([gl.getParameter(gl.MAX_TEXTURE_SIZE), gl.getParameter(gl.MAX_VIEWPORT_DIMS)].join('|'))
    }
  } catch { parts.push('webgl-blocked') }

  try {
    const check = (font) => {
      const s = document.createElement('span')
      s.style.cssText = `font:72px ${font};position:absolute;left:-9999px`
      document.body.appendChild(s)
      const w = s.offsetWidth
      document.body.removeChild(s)
      return w
    }
    const fonts = ['Arial','Courier New','Georgia','Times New Roman','Verdana',
                   'Comic Sans MS','Impact','Trebuchet MS','Helvetica']
    const base = check('monospace')
    parts.push(fonts.filter(f => check(`${f}, monospace`) !== base).join(',') || 'default-fonts')
  } catch { parts.push('fonts-blocked') }

  const raw = parts.join('|||')
  const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(raw))
  return Array.from(new Uint8Array(buf)).map(b => b.toString(16).padStart(2, '0')).join('')
}