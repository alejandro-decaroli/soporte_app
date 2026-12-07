<script lang="ts">
	import { onMount } from 'svelte';
	import { apiFetch, ApiError, formatDateTime } from '$lib/api';
	import StatusBadge from '$lib/components/StatusBadge.svelte';
	import { auth } from '$lib/stores/auth.svelte';
	import type { Ticket } from '$lib/types';
	import { MessageSquare, Send } from 'lucide-svelte';

	let tickets = $state<Ticket[]>([]);
	let loading = $state(true);
	let errorMsg = $state('');
	let selectedId = $state<number | null>(null);
	let commentBody = $state('');
	let sendingComment = $state(false);

	const selectedTicket = $derived(tickets.find((t) => t.id === selectedId) ?? null);

	async function loadMine() {
		loading = true;
		errorMsg = '';
		try {
			tickets = await apiFetch<Ticket[]>('/api/tickets/mine');
			if (tickets.length > 0 && selectedId === null) {
				selectedId = tickets[0].id;
			}
		} catch (e) {
			errorMsg = e instanceof ApiError ? e.message : 'Debés iniciar sesión para ver tus tickets.';
		} finally {
			loading = false;
		}
	}

	onMount(() => {
		loadMine();
	});

	async function submitComment(event: SubmitEvent) {
		event.preventDefault();
		if (!selectedTicket || !commentBody.trim()) return;
		sendingComment = true;
		try {
			const created = await apiFetch<Ticket['comments'][number]>(
				`/api/tickets/${selectedTicket.id}/comments`,
				{
					method: 'POST',
					body: JSON.stringify({ body: commentBody, is_internal: false })
				}
			);
			selectedTicket.comments = [...selectedTicket.comments, created];
			commentBody = '';
		} catch (e) {
			errorMsg = e instanceof ApiError ? e.message : 'No se pudo enviar el comentario.';
		} finally {
			sendingComment = false;
		}
	}
</script>

<div class="space-y-6">
	<div class="flex items-center justify-between">
		<div>
			<h1 class="text-2xl font-bold text-slate-900">Mis Tickets</h1>
			<p class="text-sm text-slate-600">Historial de solicitudes enviadas con tu perfil.</p>
		</div>
		<a
			href="/"
			class="rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
		>
			Nuevo Ticket
		</a>
	</div>

	{#if !auth.loaded || loading}
		<p class="text-sm text-slate-500">Cargando tus tickets...</p>
	{:else if errorMsg}
		<div class="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
			{errorMsg}
		</div>
	{:else if tickets.length === 0}
		<div class="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-600">
			Todavía no creaste tickets con tu perfil.
		</div>
	{:else}
		<div class="grid gap-6 lg:grid-cols-5">
			<div class="space-y-2.5 lg:col-span-2">
				{#each tickets as t}
					<button
						type="button"
						onclick={() => (selectedId = t.id)}
						class={`w-full rounded-xl border p-4 text-left transition ${
							selectedId === t.id
								? 'border-indigo-500 bg-indigo-50/50 ring-2 ring-indigo-500/20'
								: 'border-slate-200 bg-white hover:border-slate-300'
						}`}
					>
						<div class="flex items-center justify-between gap-2">
							<span class="font-mono text-xs font-semibold text-indigo-600">{t.tracking_code}</span>
							<StatusBadge kind="ticket" value={t.status} />
						</div>
						<p class="mt-1 font-semibold text-slate-900">{t.title}</p>
						<p class="mt-1 text-xs text-slate-500">{t.category.name} · {formatDateTime(t.created_at)}</p>
					</button>
				{/each}
			</div>

			{#if selectedTicket}
				<div class="space-y-5 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs lg:col-span-3">
					<div class="flex flex-wrap items-start justify-between gap-2 border-b border-slate-100 pb-4">
						<div>
							<span class="font-mono text-xs font-semibold text-indigo-600">
								{selectedTicket.tracking_code}
							</span>
							<h2 class="mt-1 text-xl font-bold text-slate-900">{selectedTicket.title}</h2>
							<p class="text-xs text-slate-500">
								{selectedTicket.category.name} · Creado el {formatDateTime(selectedTicket.created_at)}
							</p>
						</div>
						<div class="flex gap-2">
							<StatusBadge kind="priority" value={selectedTicket.priority} />
							<StatusBadge kind="ticket" value={selectedTicket.status} />
						</div>
					</div>

					<p class="whitespace-pre-line rounded-xl bg-slate-50 p-4 text-sm text-slate-800">
						{selectedTicket.description}
					</p>

					<div class="space-y-3 border-t border-slate-100 pt-4">
						<h3 class="flex items-center gap-2 text-sm font-semibold text-slate-800">
							<MessageSquare class="h-4 w-4 text-slate-500" />
							Conversación ({selectedTicket.comments.length})
						</h3>
						{#each selectedTicket.comments as comment}
							<div class="rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm">
								<div class="flex justify-between text-xs text-slate-500">
									<span class="font-semibold text-slate-800">{comment.author_name}</span>
									<span>{formatDateTime(comment.created_at)}</span>
								</div>
								<p class="mt-1 whitespace-pre-line text-slate-700">{comment.body}</p>
							</div>
						{/each}

						<form onsubmit={submitComment} class="flex gap-2 pt-2">
							<input
								type="text"
								bind:value={commentBody}
								placeholder="Agregar comentario para Sistemas..."
								required
								class="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
							/>
							<button
								type="submit"
								disabled={sendingComment}
								class="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
							>
								<Send class="h-4 w-4" />
								Enviar
							</button>
						</form>
					</div>
				</div>
			{/if}
		</div>
	{/if}
</div>
