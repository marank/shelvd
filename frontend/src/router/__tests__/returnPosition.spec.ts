import { beforeEach, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import { installReturnPosition } from '../returnPosition'

const wait = (ms = 60) => new Promise((resolve) => setTimeout(resolve, ms))
const page = () => document.querySelector('.page [data-scroller]')!

/** A new page, as the view of the next address would bring it. */
function show() {
  document.body.innerHTML = '<div class="page"><div data-scroller></div></div>'
}

async function start() {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/:any(.*)', component: { template: '<i />' } }],
  })
  installReturnPosition(router)
  router.afterEach(show)
  await router.push('/list')
  page().scrollTop = 700
  await router.push('/game')
  await wait()
  return router
}

beforeEach(show)

it('leads back to where a list was left, but opens a page at its top', async () => {
  const router = await start()
  expect(page().scrollTop).toBe(0)
  router.back()
  await wait()
  expect(page().scrollTop).toBe(700)
  await router.push('/list?again')
  await wait()
  expect(page().scrollTop).toBe(0)
})

it('holds the place while the list is laid out, until somebody scrolls', async () => {
  const router = await start()
  router.back()
  await wait()
  page().scrollTop = 0
  await wait()
  expect(page().scrollTop).toBe(700)
  window.dispatchEvent(new Event('wheel'))
  page().scrollTop = 20
  await wait()
  expect(page().scrollTop).toBe(20)
})
