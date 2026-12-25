/* Site search for the static copy: reads search/index.json and lists matches
   the way the WordPress search page did (title matches first, then newest). */
;(function () {
  var box = document.getElementById('ffc-results')
  if (!box) return
  var root = box.getAttribute('data-root')
  var params = new URLSearchParams(window.location.search)
  var query = (params.get('s') || '').trim()
  var page = Math.max(1, parseInt(params.get('page'), 10) || 1)
  var size = Number(box.getAttribute('data-size')) || 5

  function make(tag, cls, text) {
    var el = document.createElement(tag)
    if (cls) el.className = cls
    if (text) el.textContent = text
    return el
  }
  function plain(s) {
    return s
      .toLowerCase()
      .replace(/[\u2018\u2019]/g, "'")
      .replace(/[\u201c\u201d]/g, '"')
  }
  function words(q) {
    var out = []
    plain(q).replace(/"([^"]+)"|(\S+)/g, function (_, phrase, word) {
      out.push(phrase || word)
    })
    return out
  }
  function rank(entry, terms, whole) {
    var title = plain(entry.title)
    if (title.indexOf(whole) >= 0) return 0
    var hits = terms.filter(function (t) {
      return title.indexOf(t) >= 0
    }).length
    if (hits === terms.length) return 1
    if (hits) return 2
    return plain(entry.text).indexOf(whole) >= 0 ? 3 : 4
  }
  function find(entries) {
    var terms = words(query)
    if (!terms.length) return entries
    var whole = plain(query).replace(/"/g, '')
    return entries
      .filter(function (e) {
        var all = plain(e.title + ' ' + e.text)
        return terms.every(function (t) {
          return all.indexOf(t) >= 0
        })
      })
      .map(function (e, i) {
        return { e: e, i: i, r: rank(e, terms, whole) }
      })
      .sort(function (a, b) {
        return a.r - b.r || a.i - b.i
      })
      .map(function (x) {
        return x.e
      })
  }
  function card(e) {
    var art = make('article', 'et_pb_post')
    if (e.image) {
      var pic = make('a', 'entry-featured-image-url')
      pic.href = root + e.url
      var img = make('img')
      img.src = root + e.image
      img.alt = e.title
      img.width = 1080
      img.height = 675
      pic.appendChild(img)
      art.appendChild(pic)
    }
    var h = make('h2', 'entry-title')
    var a = make('a', '', e.title)
    a.href = root + e.url
    h.appendChild(a)
    art.appendChild(h)
    if (e.date) {
      var meta = make('p', 'post-meta')
      if (e.by) {
        meta.appendChild(document.createTextNode('by '))
        meta.appendChild(make('span', 'author vcard', e.by))
        meta.appendChild(document.createTextNode(' | '))
      }
      meta.appendChild(make('span', 'published', e.date))
      ;(e.cats || []).forEach(function (c, i) {
        meta.appendChild(document.createTextNode(i ? ', ' : ' | '))
        var link = make('a', '', c[0])
        link.href = root + c[1]
        meta.appendChild(link)
      })
      art.appendChild(meta)
    }
    var short = e.text.length > 270 ? e.text.slice(0, 270).replace(/\s+\S*$/, '') + '...' : e.text
    art.appendChild(document.createTextNode(short))
    return art
  }
  function pager(n, text, side) {
    var div = make('div', side)
    if (n) {
      var a = make('a', '', text)
      a.href = '?s=' + encodeURIComponent(query) + '&page=' + n
      div.appendChild(a)
    }
    return div
  }

  document.querySelectorAll('input[name="s"]').forEach(function (i) {
    i.value = query
  })
  if (query) document.title = query + ' | ' + box.getAttribute('data-site')

  fetch(root + 'search/index.json')
    .then(function (r) {
      if (!r.ok) throw new Error(r.status)
      return r.json()
    })
    .then(function (entries) {
      var found = find(entries)
      box.textContent = ''
      if (!found.length) {
        box.appendChild(make('h1', 'not-found-title', 'No Results Found'))
        box.appendChild(
          make(
            'p',
            '',
            'The page you requested could not be found. Try refining your search, or use the navigation above to locate the post.'
          )
        )
        return
      }
      found.slice((page - 1) * size, page * size).forEach(function (e) {
        box.appendChild(card(e))
      })
      var nav = make('div', 'pagination clearfix')
      nav.appendChild(pager(page * size < found.length ? page + 1 : 0, '\u00ab Older Entries', 'alignleft'))
      nav.appendChild(pager(page > 1 ? page - 1 : 0, 'Next Entries \u00bb', 'alignright'))
      box.appendChild(nav)
    })
    .catch(function () {
      box.textContent = 'The search list could not be loaded. Please reload the page, or use the menu above.'
    })
})()
