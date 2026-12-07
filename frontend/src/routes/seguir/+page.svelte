<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/state';
	import { apiFetch, ApiError, formatDateTime } from '$lib/api';
	import StatusBadge from '$lib/components/StatusBadge.svelte';
	import type { TicketPublicTrack } from '$lib/types';
	import { Check, Clock, MessageSquare, Search } from 'lucide-svelte';

	let codeInput = $state('');
	let loading = $state(false);
	let errorMsg = $state('');
	let ticket = $state<TicketPublicTrack | null>(null);

	const steps = [
		{ key: 'pendiente', label: 'Pendiente' },
		{ key: 'aprobado', label: 'Aprobado' },
		{ key: 'cumplido', label: 'Cumplido' }
	] as const;

	function stepIndex(status: string): number {
		if (status === 'cumplido') return 2;
		if (status === 'aprobado') return 1;
		return 0;
	}

	async function lookup(code: string) {
		const trimmed = code.trim();
		if (!trimmed) return;
		loading = true;
		errorMsg = '';
		ticket = null;
		try {
			ticket = await apiFetch<TicketPublicTrack>(`/api/tickets/track/${encodeURIComponent(trimmed)}`);
		} catch (e) {
			errorMsg = e instanceof ApiError ? e.message : 'No se pudo consultar el ticket.';
		} finally {
			loading = false;
		}
	}

	onMount(() => {
		const initialCode = page.url.searchParams.get('code');
		if (initialCode) {
			codeInput = initialCode;
			lookup(initialCode);
		}
	});

	function handleSubmit(event: SubmitEvent) {
		event.preventDefault();
		lookup(codeInput);
	}
</script>

<div class="mx-auto max-w-3xl space-y-6">
	<div>
		<h1 class="text-2xl font-bold text-slate-900">Seguimiento de Ticket</h1>
		<p class="mt-1 text-sm text-slate-600">
			Ingresá el código de seguimiento que recibiste al crear tu solicitud (ej. <code class="font-mono">TCK-A1B2C3D4</code>).
		</p>
	</div>

	<form onsubmit={handleSubmit} class="flex gap-2">
		<input
			type="text"
			bind:value={codeInput}
			placeholder="Ingresá tu código TCK-..."
			required
			class="flex-1 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm uppercase shadow-xs focus:border-indigo-500 focus:outline-none"
		/>
		<button
			type="submit"
			disabled={loading}
			class="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white shadow-xs hover:bg-indigo-700 disabled:opacity-50"
		>
			<Search class="h-4 w-4" />
			{loading ? 'Buscando...' : 'Consultar'}
		</button>
	</form>

	{#if errorMsg}
		<div class="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
			{errorMsg}
		</div>
	{/if}

	{#if ticket}
		{@const currentStep = stepIndex(ticket.status)}
		<div class="space-y-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
			<div class="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-4">
				<div>
					<span class="font-mono text-xs font-semibold text-indigo-600">{ticket.tracking_code}</span>
					<h2 class="mt-1 text-xl font-bold text-slate-900">{ticket.title}</h2>
					<p class="mt-1 text-xs text-slate-500">
						{ticket.category_name} · Solicitado por {ticket.requester_name} ({ticket.requester_department})
					</p>
				</div>
				<div class="flex items-center gap-2">
					<StatusBadge kind="priority" value={ticket.priority} />
					<StatusBadge kind="ticket" value={ticket.status} />
				</div>
			</div>

			<!-- Línea de tiempo de estados -->
			<div class="grid grid-cols-3 gap-2">
				{#each steps as step, idx}
					{@const reached = idx <= currentStep}
					<div class={`rounded-xl border p-3 ${reached ? 'border-indigo-200 bg-indigo-50/70' : 'border-slate-200 bg-slate-50'}`}>
						<div class="flex items-center gap-2">
							<div
								class={`flex h-6 w-6 items-center justify-center rounded-full text-xs font-bold ${
									reached ? 'bg-indigo-600 text-white' : 'bg-slate-200 text-slate-500'
								}`}
							>
								{#if reached}
									<Check class="h-3.5 w-3.5" />
								{:else}
									{idx + 1}
								{/if}
							</div>
							<span class={`text-sm font-semibold ${reached ? 'text-indigo-950' : 'text-slate-500'}`}>
								{step.label}
							</span>
						</div>
						<p class="mt-1.5 text-[11px] text-slate-500">
							{#if step.key === 'pendiente'}
								{formatDateTime(ticket.created_at)}
							{:else if step.key === 'aprobado'}
								{ticket.approved_at ? formatDateTime(ticket.approved_at) : 'En espera'}
							{:else}
								{ticket.fulfilled_at ? formatDateTime(ticket.fulfilled_at) : 'En espera'}
							{/if}
						</p>
					</div>
				{/each}
			</div>

			<div class="space-y-1.5">
				<h3 class="text-xs font-semibold uppercase tracking-wide text-slate-500">Descripción</h3>
				<p class="whitespace-pre-line rounded-xl bg-slate-50 p-4 text-sm text-slate-800">
					{ticket.description}
				</p>
			</div>

			<div class="space-y-3 border-t border-slate-100 pt-4">
				<h3 class="flex items-center gap-2 text-sm font-semibold text-slate-800">
					<MessageSquare class="h-4 w-4 text-slate-500" />
					Actualizaciones de Sistemas ({ticket.comments.length})
				</h3>
				{#if ticket.comments.length === 0}
					<p class="flex items-center gap-1.5 text-sm text-slate-500">
						<Clock class="h-4 w-4" />
						Aún no hay comentarios públicos en este ticket.
					</p>
				{:else}
					<div class="space-y-2.5">
						{#each ticket.comments as comment}
							<div class="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
								<div class="flex items-center justify-between text-xs text-slate-500">
									<span class="font-semibold text-slate-800">{comment.author_name}</span>
									<span>{formatDateTime(comment.created_at)}</span>
								</div>
								<p class="mt-1.5 whitespace-pre-line text-sm text-slate-700">{comment.body}</p>
							</div>
						{/each}
					</div>
				{/if}
			</div>
		</div>
	{/if}
</div>
