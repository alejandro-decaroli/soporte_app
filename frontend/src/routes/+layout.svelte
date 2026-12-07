<script lang="ts">
	import '../app.css';
	import { onMount } from 'svelte';
	import Navbar from '$lib/components/Navbar.svelte';
	import { auth } from '$lib/stores/auth.svelte';

	let { children } = $props();

	onMount(() => {
		auth.loadUser();
	});
</script>

<div class="min-h-screen flex flex-col bg-slate-50">
	<Navbar />
	<main class="mx-auto w-full max-w-7xl flex-1 px-4 py-8 sm:px-6">
		{@render children()}
	</main>
</div>
