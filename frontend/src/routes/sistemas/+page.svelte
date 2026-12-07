<script lang="ts">
	import { onMount } from 'svelte';
	import { apiFetch, ApiError, formatDateTime } from '$lib/api';
	import StatusBadge from '$lib/components/StatusBadge.svelte';
	import type { Ticket, TicketCategory, TicketStatus } from '$lib/types';
	import { ArrowRight, RefreshCw, Search } from 'lucide-svelte';

	let tickets = $state<Ticket[]>([]);
	let categories = $state<TicketCategory[]>([]);
	let loading = $state(true);
	let errorMsg = $state('');

	let statusFilter = $state<TicketStatus | ''>('');
	let categoryFilter = $state<string>('');
	let search = $state('');

	const counts = $derived.by(() => ({
		total: tickets.length,
		pendiente: tickets.filter((t) => t.status === 'pendiente').length,
		aprobado: tickets.filter((t) => t.status === 'aprobado').length,
		cumplido: tickets.filter((t) => t.status === 'cumplido').length
	}));

	async function loadData() {
		loading = true;
		errorMsg = '';
		try {
			const params = new URLSearchParams();
			if (statusFilter) params.set('status', statusFilter);
			if (categoryFilter) params.set('category_id', categoryFilter);
			if (search.trim()) params.set('search', search.trim());
			const query = params.toString() ? `?${params.toString()}` : '';

			const [loadedTickets, loadedCats] = await Promise.all([
				apiFetch<Ticket[]>(`/api/tickets${query}`),
				categories.length ? Promise.resolve(categories) : apiFetch<TicketCategory[]>('/api/categories')
			]);
			tickets = loadedTickets;
			categories = loadedCats;
		} catch (e) {
			errorMsg = e instanceof ApiError ? e.message : 'Acceso restringido al equipo de Sistemas.';
		} finally {
			loading = false;
		}
	}

	onMount(() => {
		loadData();
	});

	function handleFilterSubmit(event: SubmitEvent) {
		event.preventDefault();
		loadData();
	}
</script>

<div class="space-y-6">
	<div class="flex flex-wrap items-center justify-between gap-3">
		<div>
			<h1 class="text-2xl font-bold text-slate-900">Panel de Sistemas · Tickets</h1>
			<p class="text-sm text-slate-600">Gestión completa de solicitudes de toda la empresa.</p>
		</div>
		<button
			type="button"
			onclick={loadData}
			class="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
		>
			<RefreshCw class="h-4 w-4" />
			Actualizar
		</button>
	</div>

	{#if errorMsg}
		<div class="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
			{errorMsg}
		</div>
	{:else}
		<div class="grid gap-4 sm:grid-cols-4">
			<div class="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
				<span class="text-xs font-medium text-slate-500">Mostrados</span>
				<p class="mt-1 text-2xl font-bold text-slate-900">{counts.total}</p>
			</div>
			<div class="rounded-2xl border border-amber-200 bg-amber-50/60 p-4 shadow-xs">
				<span class="text-xs font-medium text-amber-800">Pendientes</span>
				<p class="mt-1 text-2xl font-bold text-amber-900">{counts.pendiente}</p>
			</div>
			<div class="rounded-2xl border border-blue-200 bg-blue-50/60 p-4 shadow-xs">
				<span class="text-xs font-medium text-blue-800">Aprobados</span>
				<p class="mt-1 text-2xl font-bold text-blue-900">{counts.aprobado}</p>
			</div>
			<div class="rounded-2xl border border-emerald-200 bg-emerald-50/60 p-4 shadow-xs">
				<span class="text-xs font-medium text-emerald-800">Cumplidos</span>
				<p class="mt-1 text-2xl font-bold text-emerald-900">{counts.cumplido}</p>
			</div>
		</div>

		<form
			onsubmit={handleFilterSubmit}
			class="flex flex-wrap items-end gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-xs"
		>
			<div class="min-w-[200px] flex-1">
				<label for="f-search" class="mb-1 block text-xs font-medium text-slate-600">Buscar</label>
				<div class="relative">
					<Search class="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
					<input
						id="f-search"
						type="text"
						bind:value={search}
						placeholder="Código TCK-, asunto, solicitante o sector..."
						class="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-indigo-500 focus:outline-none"
					/>
				</div>
			</div>

			<div class="w-44">
				<label for="f-status" class="mb-1 block text-xs font-medium text-slate-600">Estado</label>
				<select
					id="f-status"
					bind:value={statusFilter}
					onchange={loadData}
					class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
				>
					<option value="">Todos</option>
					<option value="pendiente">Pendiente</option>
					<option value="aprobado">Aprobado</option>
					<option value="cumplido">Cumplido</option>
				</select>
			</div>

			<div class="w-56">
				<label for="f-cat" class="mb-1 block text-xs font-medium text-slate-600">Categoría</label>
				<select
					id="f-cat"
					bind:value={categoryFilter}
					onchange={loadData}
					class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
				>
					<option value="">Todas</option>
					{#each categories as cat}
						<option value={String(cat.id)}>{cat.name}</option>
					{/each}
				</select>
			</div>

			<button
				type="submit"
				class="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
			>
				Filtrar
			</button>
		</form>

		<div class="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs">
			{#if loading}
				<div class="p-8 text-center text-sm text-slate-500">Cargando tickets...</div>
			{:else if tickets.length === 0}
				<div class="p-8 text-center text-sm text-slate-500">No hay tickets con los filtros aplicados.</div>
			{:else}
				<div class="overflow-x-auto">
					<table class="min-w-full divide-y divide-slate-200 text-left text-sm">
						<thead class="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-500">
							<tr>
								<th class="px-4 py-3">Código</th>
								<th class="px-4 py-3">Asunto / Categoría</th>
								<th class="px-4 py-3">Solicitante</th>
								<th class="px-4 py-3">Estado</th>
								<th class="px-4 py-3">Prioridad</th>
								<th class="px-4 py-3">Asignado</th>
								<th class="px-4 py-3">Fecha</th>
								<th class="px-4 py-3"></th>
							</tr>
						</thead>
						<tbody class="divide-y divide-slate-100">
							{#each tickets as t}
								<tr class="hover:bg-slate-50/80">
									<td class="whitespace-nowrap px-4 py-3 font-mono text-xs font-semibold text-indigo-700">
										{t.tracking_code}
									</td>
									<td class="px-4 py-3">
										<p class="font-medium text-slate-900">{t.title}</p>
										<p class="text-xs text-slate-500">
											{t.category.name}
											{#if !t.requester_user_id}
												· <span class="text-slate-400">Sin perfil</span>
											{/if}
										</p>
									</td>
									<td class="px-4 py-3">
										<p class="text-slate-800">{t.requester_name}</p>
										<p class="text-xs text-slate-500">{t.requester_department}</p>
									</td>
									<td class="whitespace-nowrap px-4 py-3">
										<StatusBadge kind="ticket" value={t.status} />
									</td>
									<td class="whitespace-nowrap px-4 py-3">
										<StatusBadge kind="priority" value={t.priority} />
									</td>
									<td class="whitespace-nowrap px-4 py-3 text-xs text-slate-600">
										{t.assigned_to_name ?? 'Sin asignar'}
									</td>
									<td class="whitespace-nowrap px-4 py-3 text-xs text-slate-500">
										{formatDateTime(t.created_at)}
									</td>
									<td class="whitespace-nowrap px-4 py-3 text-right">
										<a
											href={`/sistemas/tickets/${t.id}`}
											class="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
										>
											Gestionar
											<ArrowRight class="h-3.5 w-3.5" />
										</a>
									</td>
								</tr>
							{/each}
						</tbody>
					</table>
				</div>
			{/if}
		</div>
	{/if}
</div>
