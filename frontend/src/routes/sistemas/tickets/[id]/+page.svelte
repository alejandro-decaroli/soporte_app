<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/state';
	import { apiFetch, ApiError, formatDate, formatDateTime } from '$lib/api';
	import StatusBadge from '$lib/components/StatusBadge.svelte';
	import type { HardwareItem, HardwareLoan, Ticket, TicketPriority, TicketStatus, User } from '$lib/types';
	import { ArrowLeft, Laptop, Lock, MessageSquare, Send } from 'lucide-svelte';

	let ticket = $state<Ticket | null>(null);
	let staffUsers = $state<User[]>([]);
	let availableHardware = $state<HardwareItem[]>([]);
	let linkedLoans = $state<HardwareLoan[]>([]);
	let loading = $state(true);
	let errorMsg = $state('');
	let successMsg = $state('');

	let statusVal = $state<TicketStatus>('pendiente');
	let priorityVal = $state<TicketPriority>('media');
	let assignedToVal = $state<string>('');
	let saving = $state(false);

	let commentBody = $state('');
	let commentInternal = $state(false);
	let sendingComment = $state(false);

	let selectedHardwareId = $state<string>('');
	let expectedReturnAt = $state<string>('');
	let lending = $state(false);

	const ticketId = $derived(page.params.id);

	async function loadAll() {
		loading = true;
		errorMsg = '';
		try {
			const [t, users, items, loans] = await Promise.all([
				apiFetch<Ticket>(`/api/tickets/${ticketId}`),
				apiFetch<User[]>('/api/users'),
				apiFetch<HardwareItem[]>('/api/hardware/items?status=disponible'),
				apiFetch<HardwareLoan[]>(`/api/hardware/loans?ticket_id=${ticketId}`)
			]);
			ticket = t;
			statusVal = t.status;
			priorityVal = t.priority;
			assignedToVal = t.assigned_to_id ? String(t.assigned_to_id) : '';
			staffUsers = users.filter((u) => u.is_active && (u.role === 'it_staff' || u.role === 'admin'));
			availableHardware = items;
			linkedLoans = loans;
		} catch (e) {
			errorMsg = e instanceof ApiError ? e.message : 'No se pudo cargar el ticket.';
		} finally {
			loading = false;
		}
	}

	onMount(() => {
		loadAll();
	});

	async function handleUpdateTicket(event: SubmitEvent) {
		event.preventDefault();
		if (!ticket) return;
		saving = true;
		errorMsg = '';
		successMsg = '';
		try {
			ticket = await apiFetch<Ticket>(`/api/tickets/${ticket.id}`, {
				method: 'PATCH',
				body: JSON.stringify({
					status: statusVal,
					priority: priorityVal,
					assigned_to_id: assignedToVal ? Number(assignedToVal) : null
				})
			});
			successMsg = 'Ticket actualizado.';
		} catch (e) {
			errorMsg = e instanceof ApiError ? e.message : 'No se pudo actualizar.';
		} finally {
			saving = false;
		}
	}

	async function handleAddComment(event: SubmitEvent) {
		event.preventDefault();
		if (!ticket || !commentBody.trim()) return;
		sendingComment = true;
		errorMsg = '';
		try {
			const created = await apiFetch<Ticket['comments'][number]>(
				`/api/tickets/${ticket.id}/comments`,
				{
					method: 'POST',
					body: JSON.stringify({ body: commentBody, is_internal: commentInternal })
				}
			);
			ticket.comments = [...ticket.comments, created];
			commentBody = '';
			commentInternal = false;
		} catch (e) {
			errorMsg = e instanceof ApiError ? e.message : 'No se pudo agregar el comentario.';
		} finally {
			sendingComment = false;
		}
	}

	async function handleLendHardware(event: SubmitEvent) {
		event.preventDefault();
		if (!ticket || !selectedHardwareId) return;
		lending = true;
		errorMsg = '';
		successMsg = '';
		try {
			await apiFetch<HardwareLoan>('/api/hardware/loans', {
				method: 'POST',
				body: JSON.stringify({
					hardware_item_id: Number(selectedHardwareId),
					ticket_id: ticket.id,
					expected_return_at: expectedReturnAt || null
				})
			});
			selectedHardwareId = '';
			expectedReturnAt = '';
			successMsg = 'Préstamo de hardware registrado para este ticket.';
			await loadAll();
		} catch (e) {
			errorMsg = e instanceof ApiError ? e.message : 'No se pudo registrar el préstamo.';
		} finally {
			lending = false;
		}
	}
</script>

<div class="space-y-6">
	<a
		href="/sistemas"
		class="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
	>
		<ArrowLeft class="h-4 w-4" />
		Volver al panel de Sistemas
	</a>

	{#if loading}
		<p class="text-sm text-slate-500">Cargando detalle del ticket...</p>
	{:else if errorMsg && !ticket}
		<div class="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
			{errorMsg}
		</div>
	{:else if ticket}
		{#if errorMsg}
			<div class="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
				{errorMsg}
			</div>
		{/if}
		{#if successMsg}
			<div class="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800">
				{successMsg}
			</div>
		{/if}

		<div class="grid gap-6 lg:grid-cols-3">
			<!-- Columna principal -->
			<div class="space-y-6 lg:col-span-2">
				<div class="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
					<div class="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-4">
						<div>
							<span class="font-mono text-xs font-semibold text-indigo-600">{ticket.tracking_code}</span>
							<h1 class="mt-1 text-xl font-bold text-slate-900">{ticket.title}</h1>
							<p class="mt-1 text-xs text-slate-500">
								{ticket.category.name} · {ticket.requester_name} ({ticket.requester_email} · {ticket.requester_department})
							</p>
						</div>
						<div class="flex gap-2">
							<StatusBadge kind="priority" value={ticket.priority} />
							<StatusBadge kind="ticket" value={ticket.status} />
						</div>
					</div>

					<p class="whitespace-pre-line rounded-xl bg-slate-50 p-4 text-sm text-slate-800">
						{ticket.description}
					</p>

					<div class="grid gap-2 text-xs text-slate-500 sm:grid-cols-3">
						<div>Creado: <strong class="text-slate-700">{formatDateTime(ticket.created_at)}</strong></div>
						<div>Aprobado: <strong class="text-slate-700">{formatDateTime(ticket.approved_at)}</strong></div>
						<div>Cumplido: <strong class="text-slate-700">{formatDateTime(ticket.fulfilled_at)}</strong></div>
					</div>
				</div>

				<!-- Comentarios -->
				<div class="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
					<h2 class="flex items-center gap-2 text-base font-semibold text-slate-900">
						<MessageSquare class="h-4 w-4 text-slate-500" />
						Seguimiento y Notas ({ticket.comments.length})
					</h2>

					<div class="space-y-2.5">
						{#if ticket.comments.length === 0}
							<p class="text-sm text-slate-500">Todavía no hay comentarios.</p>
						{:else}
							{#each ticket.comments as c}
								<div
									class={`rounded-xl border p-3.5 text-sm ${
										c.is_internal
											? 'border-amber-200 bg-amber-50/70'
											: 'border-slate-200 bg-slate-50'
									}`}
								>
									<div class="flex items-center justify-between text-xs text-slate-500">
										<span class="flex items-center gap-1.5 font-semibold text-slate-800">
											{c.author_name}
											{#if c.is_internal}
												<span class="inline-flex items-center gap-1 rounded-full bg-amber-200/80 px-2 py-0.5 text-[10px] font-semibold text-amber-900">
													<Lock class="h-2.5 w-2.5" />
													Nota interna
												</span>
											{/if}
										</span>
										<span>{formatDateTime(c.created_at)}</span>
									</div>
									<p class="mt-1.5 whitespace-pre-line text-slate-700">{c.body}</p>
								</div>
							{/each}
						{/if}
					</div>

					<form onsubmit={handleAddComment} class="space-y-3 border-t border-slate-100 pt-4">
						<textarea
							rows="3"
							bind:value={commentBody}
							required
							placeholder="Escribí una actualización para el solicitante o una nota interna..."
							class="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
						></textarea>
						<div class="flex flex-wrap items-center justify-between gap-3">
							<label class="flex items-center gap-2 text-xs font-medium text-slate-700">
								<input type="checkbox" bind:checked={commentInternal} class="rounded border-slate-300" />
								Solo visible para Sistemas (nota interna)
							</label>
							<button
								type="submit"
								disabled={sendingComment}
								class="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
							>
								<Send class="h-4 w-4" />
								{sendingComment ? 'Enviando...' : 'Publicar'}
							</button>
						</div>
					</form>
				</div>
			</div>

			<!-- Barra lateral de gestión -->
			<div class="space-y-6">
				<form
					onsubmit={handleUpdateTicket}
					class="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs"
				>
					<h2 class="text-sm font-semibold uppercase tracking-wide text-slate-700">
						Estado y Asignación
					</h2>

					<div>
						<label for="st-select" class="mb-1 block text-xs font-medium text-slate-600">Estado</label>
						<select
							id="st-select"
							bind:value={statusVal}
							class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
						>
							<option value="pendiente">Pendiente</option>
							<option value="aprobado">Aprobado</option>
							<option value="cumplido">Cumplido</option>
						</select>
					</div>

					<div>
						<label for="pr-select" class="mb-1 block text-xs font-medium text-slate-600">Prioridad</label>
						<select
							id="pr-select"
							bind:value={priorityVal}
							class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
						>
							<option value="baja">Baja</option>
							<option value="media">Media</option>
							<option value="alta">Alta</option>
						</select>
					</div>

					<div>
						<label for="as-select" class="mb-1 block text-xs font-medium text-slate-600">
							Técnico asignado
						</label>
						<select
							id="as-select"
							bind:value={assignedToVal}
							class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
						>
							<option value="">Sin asignar</option>
							{#each staffUsers as u}
								<option value={String(u.id)}>{u.full_name}</option>
							{/each}
						</select>
					</div>

					<button
						type="submit"
						disabled={saving}
						class="w-full rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
					>
						{saving ? 'Guardando...' : 'Guardar cambios'}
					</button>
				</form>

				<!-- Préstamos de hardware asociados -->
				<div class="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
					<div class="flex items-center justify-between">
						<h2 class="flex items-center gap-1.5 text-sm font-semibold uppercase tracking-wide text-slate-700">
							<Laptop class="h-4 w-4 text-slate-500" />
							Hardware Prestado
						</h2>
						<a href="/sistemas/hardware" class="text-xs font-medium text-indigo-600 hover:underline">
							Ir a Hardware
						</a>
					</div>

					{#if linkedLoans.length > 0}
						<div class="space-y-2">
							{#each linkedLoans as loan}
								<div class="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
									<div class="flex items-center justify-between font-semibold text-slate-800">
										<span>{loan.hardware_asset_tag} · {loan.hardware_name}</span>
										<span class={loan.is_returned ? 'text-emerald-700' : 'text-amber-700'}>
											{loan.is_returned ? 'Devuelto' : 'Prestado'}
										</span>
									</div>
									<p class="mt-1 text-slate-500">
										Entregado el {formatDateTime(loan.loaned_at)}
										{#if loan.expected_return_at}
											· Devolución est.: {formatDate(loan.expected_return_at)}
										{/if}
									</p>
								</div>
							{/each}
						</div>
					{:else}
						<p class="text-xs text-slate-500">Sin piezas prestadas vinculadas a este ticket.</p>
					{/if}

					<form onsubmit={handleLendHardware} class="space-y-3 border-t border-slate-100 pt-3">
						<span class="block text-xs font-semibold text-slate-700">Prestar pieza al solicitante</span>
						<select
							bind:value={selectedHardwareId}
							class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs focus:border-indigo-500 focus:outline-none"
						>
							<option value="">Seleccionar hardware disponible...</option>
							{#each availableHardware as item}
								<option value={String(item.id)}>
									{item.asset_tag} — {item.name} ({item.category})
								</option>
							{/each}
						</select>
						<div>
							<label for="exp-ret" class="mb-1 block text-[11px] text-slate-500">
								Fecha estimada de devolución (opcional)
							</label>
							<input
								id="exp-ret"
								type="date"
								bind:value={expectedReturnAt}
								class="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-xs focus:border-indigo-500 focus:outline-none"
							/>
						</div>
						<button
							type="submit"
							disabled={lending || !selectedHardwareId}
							class="w-full rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-2 text-xs font-semibold text-indigo-700 hover:bg-indigo-100 disabled:opacity-50"
						>
							{lending ? 'Registrando...' : 'Registrar préstamo'}
						</button>
					</form>
				</div>
			</div>
		</div>
	{/if}
</div>
