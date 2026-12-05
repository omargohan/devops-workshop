<script setup>
import { ref, onMounted } from 'vue';

const dishes = ref([]);
const results = ref({ total: 0, counts: {} });
const loading = ref(true);
const pending = ref('');
const loadError = ref('');
const resultError = ref('');
const voteError = ref('');
const message = ref('');
const shareUrl = window.location.origin + window.location.pathname;
let revision = 0;
async function request(path, options = {}) {
  const response = await fetch(path, { ...options, cache: 'no-store' });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.error || `Request failed (${response.status}).`);
  }
  return response.json();
}
async function refresh() {
  try {
    const current = ++revision;
    const body = await request('/api/results');
    if (current === revision) { results.value = body; resultError.value = ''; }
  } catch (error) {
    resultError.value = `Results unavailable: ${error.message} Retrying automatically.`;
  }
}
async function loadDishes() {
  loading.value = true;
  loadError.value = '';
  try { dishes.value = (await request('/api/dishes')).dishes; }
  catch (error) { loadError.value = `Could not load dishes: ${error.message}`; }
  finally { loading.value = false; }
}
async function poll() {
  // Skip polling during a vote so an older GET cannot overwrite its response.
  if (!pending.value) await refresh();
  setTimeout(poll, 2000);
}
async function vote(dish) {
  if (pending.value) return;
  revision++;
  pending.value = dish.id;
  message.value = '';
  voteError.value = '';
  try {
    await request('/api/votes', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ dish: dish.id }) });
    message.value = `Your vote for ${dish.name} was saved. You can vote again!`;
  } catch (error) {
    voteError.value = `Vote not confirmed: ${error.message} If the connection dropped, it may already have been counted.`;
  } finally {
    pending.value = '';
    await refresh();
  }
}
const percent = id => results.value.total ? Math.round((results.value.counts[id] || 0) / results.value.total * 100) : 0;
onMounted(() => { loadDishes(); poll(); });
</script>

<template>
  <main>
    <header>
      <p class="eyebrow">A taste of Tunisia</p>
      <h1>What's the best dish in Tunisia?</h1>
      <p>Pick a favourite, watch the table turn, and come back for seconds.</p>
      <p class="note">A friendly, informal poll. Repeat voting is deliberately allowed. No accounts or identity tracking.</p>
    </header>
    <section aria-labelledby="menu-heading">
      <h2 id="menu-heading">On the menu</h2>
      <p v-if="loading" role="status">Loading dishes...</p>
      <div v-if="loadError" role="alert"><p>{{ loadError }}</p><button @click="loadDishes">Try again</button></div>
      <div class="cards" :aria-busy="Boolean(pending)">
        <article v-for="dish in dishes" :key="dish.id" class="card">
          <img :src="`/dishes/${dish.id}.jpg`" :alt="dish.name" width="640" height="420" />
          <div class="card-body">
            <h3>{{ dish.name }}</h3><p>{{ dish.description }}</p>
            <button :disabled="Boolean(pending)" @click="vote(dish)">{{ pending === dish.id ? 'Saving vote...' : `Vote for ${dish.name}` }}</button>
          </div>
        </article>
      </div>
      <p role="status">{{ message }}</p>
      <p v-if="voteError" role="alert">{{ voteError }}</p>
    </section>
    <section class="results" aria-labelledby="results-heading">
      <h2 id="results-heading">Live results</h2>
      <p>Updated every 2 seconds. <strong>{{ results.total }} votes</strong> cast.</p>
      <p v-if="!results.total">No votes yet. Be the first to choose!</p>
      <p v-if="resultError" role="alert">{{ resultError }}</p>
      <ul class="chart" aria-label="Vote counts and percentages by dish">
        <li v-for="dish in dishes" :key="dish.id">
          <div class="bar-label"><span>{{ dish.name }}</span><strong>{{ results.counts[dish.id] || 0 }} votes ({{ percent(dish.id) }}%)</strong></div>
          <div class="track" aria-hidden="true"><div class="bar" :style="{ width: `${percent(dish.id)}%` }"></div></div>
        </li>
      </ul>
    </section>
    <footer><h2>Bring friends to the table</h2><p>Share this link: <a :href="shareUrl">{{ shareUrl }}</a></p><p><a href="/dishes/ATTRIBUTION.md">Photo credits</a></p></footer>
  </main>
</template>

<style>
:root { font-family: system-ui, sans-serif; color: #292b23; background: #faf7ee; line-height: 1.6; }
* { box-sizing: border-box; }
body { margin: 0; }
main { max-width: 1150px; margin: auto; padding: 2rem 1.25rem 4rem; }
header { max-width: 760px; padding: 1rem 0 2rem; }
h1 { font-size: clamp(2rem, 5vw, 3.5rem); line-height: 1.12; margin: .5rem 0 1rem; }
h2, h3 { line-height: 1.3; }
.eyebrow { color: #854022; text-transform: uppercase; font-weight: 750; letter-spacing: .12em; }
.note { border-left: 4px solid #ad542d; padding-left: 1rem; }
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 290px), 1fr)); gap: 1.25rem; }
.card { background: white; border: 1px solid #ddd6c8; display: flex; flex-direction: column; }
.card img { width: 100%; height: 210px; object-fit: cover; background: #e8dfcd; }
.card-body { padding: 1.25rem; display: flex; flex-direction: column; flex: 1; }
.card h3 { margin: 0; font-size: 1.4rem; }
.card button { margin-top: auto; }
button { min-height: 46px; padding: .65rem 1rem; border: 0; border-radius: 4px; background: #86391e; color: white; font: inherit; font-weight: 650; cursor: pointer; }
button:hover { background: #652a16; }
button:disabled { opacity: .65; cursor: wait; }
:focus-visible { outline: 3px solid #137582; outline-offset: 4px; }
.results { margin-top: 2.5rem; border-top: 2px solid #ddd6c8; }
.chart { padding: 0; list-style: none; max-width: 850px; }
.chart li { margin: 1.25rem 0; }
.bar-label { display: flex; justify-content: space-between; gap: .5rem; flex-wrap: wrap; margin-bottom: .35rem; }
.track { height: 20px; background: #e3ddcf; border-radius: 3px; overflow: hidden; }
.bar { height: 100%; background: #246553; }
a { color: #7d331b; overflow-wrap: anywhere; }
footer { margin-top: 3rem; border-top: 1px solid #ddd6c8; }
[role=alert] { color: #922a19; font-weight: 600; }
</style>
