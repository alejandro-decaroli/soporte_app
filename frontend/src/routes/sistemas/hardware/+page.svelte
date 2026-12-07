<script lang="ts">
	import { onMount } from 'svelte';
	import { apiFetch, ApiError, formatDate, formatDateTime } from '$lib/api';
	import StatusBadge from '$lib/components/StatusBadge.svelte';
	import type { HardwareItem, HardwareLoan, HardwareStatus, User } from '$lib/types';
	import { CheckCircle2, Laptop, PackagePlus, RotateCcw } from 'lucide-svelte';

	let activeTab = $state<'loans' | 'catalog'>('loans');
	let loanFilter = $state<'active' | 'returned' | 'all'>('active');
	let search = $state('');

	let items = $state<HardwareItem[]>([]);
	let loans = $state<HardwareLoan[]>([]);
	let users = $state<User[]>([]);
	let loading = $state(true);
	let errorMsg = $state('');
	let successMsg = $state('');

	// Form nuevo ítem
	let newAssetTag = $state('');
	let newName = $state('');
	let newCategory = $state('Mouse');
	let newSerial = $state('');
	let newNotes = $state('');
	let creatingItem = $state(false);

	// Form nuevo préstamo
	let loanItemId = $state('');
	let loanUserId = $state('');
	let loanBorrowerName = $state('');
	let loanBorrowerDept = $state('');
	let loanExpectedReturn = $state('');
	let creatingLoan = $state(false);

	// Form devolución
	let returningLoan = $state<HardwareLoan | null>(null);
	let returnNotes = $state('');
	let returnNextStatus = $state<HardwareStatus>('disponible');
	let processingReturn = $state(false);

	const availableItems = $derived(items.filter((i) => i.status === 'disponible'));
	const summary = $derived({
		disponible: items.filter((i) => i.status === 'disponible').length,
		prestado: items.filter((i) => i.status === 'prestado').length,
		mantenimiento: items.filter((i) => i.status === 'mantenimiento').length
	});

	async function loadAll() {
		loading = true;
		errorMsg = '';
		try {
			const loanParams = new URLSearchParams();
			if (loanFilter === 'active') loanParams.set('active_only', 'true');
			if (loanFilter === 'returned') loanParams.set('active_only', 'false');
			if (search.trim()) loanParams.set('search', search.trim());

			const itemParams = new URLSearchParams();
			if (search.trim()) itemParams.set('search', search.trim());

			const [loadedItems, loadedLoans, loadedUsers] = await Promise.all([
				apiFetch<HardwareItem[]>(`/api/hardware/items${itemParams.toString() ? `?${itemParams}` : ''}`),
				apiFetch<HardwareLoan[]>(`/api/hardware/loans${loanParams.toString() ? `?${loanParams}` : ''}`),
				users.length ? Promise.resolve(users) : apiFetch<User[]>('/api/users')
			]);
			items = loadedItems;
			loans = loadedLoans;
			users = loadedUsers;
		} catch (e) {
			errorMsg = e instanceof ApiError ? e.message : 'Acceso restringido al equipo de Sistemas.';
		} finally {
			loading = false;
		}
	}

	onMount(() => {
		loadAll();
	});

	function isOverdue(loan: HardwareLoan): boolean {
		if (loan.is_returned || !loan.expected_return_at) return false;
		const today = new Date().toISOString().slice(0, 10);
		return loan.expected_return_at < today;
	}

	async function handleCreateItem(event: SubmitEvent) {
		event.preventDefault();
		creatingItem = true;
		errorMsg = '';
		successMsg = '';
		try {
			await apiFetch('/api/hardware/items', {
				method: 'POST',
				body: JSON.stringify({
					asset_tag: newAssetTag,
					name: newName,
					category: newCategory,
					serial_number: newSerial || null,
					notes: newNotes
				})
			});
			newAssetTag = '';
			newName = '';
			newSerial = '';
			newNotes = '';
			successMsg = 'Pieza agregada al catálogo.';
			await loadAll();
		} catch (e) {
			errorMsg = e instanceof ApiError ? e.message : 'No se pudo agregar la pieza.';
		} finally {
			creatingItem = false;
		}
	}

	function handleSelectBorrowerUser() {
		const u = users.find((x) => String(x.id) === loanUserId);
		if (u) {
			loanBorrowerName = u.full_name;
			loanBorrowerDept = u.department;
		}
	}

	async function handleCreateLoan(event: SubmitEvent) {
		event.preventDefault();
		if (!loanItemId) return;
		creatingLoan = true;
		errorMsg = '';
		successMsg = '';
		try {
			await apiFetch('/api/hardware/loans', {
				method: 'POST',
				body: JSON.stringify({
					hardware_item_id: Number(loanItemId),
					borrower_user_id: loanUserId ? Number(loanUserId) : null,
					borrower_name: loanBorrowerName || null,
					borrower_department: loanBorrowerDept || null,
					expected_return_at: loanExpectedReturn || null
				})
			});
			loanItemId = '';
			loanUserId = '';
			loanBorrowerName = '';
			loanBorrowerDept = '';
			loanExpectedReturn = '';
			successMsg = 'Préstamo registrado correctamente.';
			await loadAll();
		} catch (e) {
			errorMsg = e instanceof ApiError ? e.message : 'No se pudo registrar el préstamo.';
		} finally {
			creatingLoan = false;
		}
	}

	async function handleConfirmReturn(event: SubmitEvent) {
		event.preventDefault();
		if (!returningLoan) return;
		processingReturn = true;
		errorMsg = '';
		successMsg = '';
		try {
			await apiFetch(`/api/hardware/loans/${returningLoan.id}/return`, {
				method: 'POST',
				body: JSON.stringify({
					return_notes: returnNotes,
					next_item_status: returnNextStatus
				})
			});
			returningLoan = null;
			returnNotes = '';
			returnNextStatus = 'disponible';
			successMsg = 'Devolución registrada.';
			await loadAll();
		} catch (e) {
			errorMsg = e instanceof ApiError ? e.message : 'No se pudo registrar la devolución.';
		} finally {
			processingReturn = false;
		}
	}

	async function changeItemStatus(item: HardwareItem, nextStatus: HardwareStatus) {
		errorMsg = '';
		try {
			await apiFetch(`/api/hardware/items/${item.id}`, {
				method: 'PATCH',
				body: JSON.stringify({ status: nextStatus })
			});
			await loadAll();
		} catch (e) {
			errorMsg = e instanceof ApiError ? e.message : 'No se pudo cambiar el estado.';
		}
	}
</script>

<div class="space-y-6">
	<div>
		<h1 class="text-2xl font-bold text-slate-900">Hardware y Préstamos</h1>
		<p class="text-sm text-slate-600">
			Control de inventario, piezas entregadas en préstamo y seguimiento de devoluciones.
		</p>
	</div>

	{#if errorMsg}
		<div class="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">{errorMsg}</div>
	{/if}
	{#if successMsg}
		<div class="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800">
			{successMsg}
		</div>
	{/if}

	<div class="grid gap-4 sm:grid-cols-3">
		<div class="rounded-2xl border border-emerald-200 bg-emerald-50/60 p-4 shadow-xs">
			<span class="text-xs font-medium text-emerald-800">Disponibles</span>
			<p class="mt-1 text-2xl font-bold text-emerald-900">{summary.disponible}</p>
		</div>
		<div class="rounded-2xl border border-amber-200 bg-amber-50/60 p-4 shadow-xs">
			<span class="text-xs font-medium text-amber-800">Actualmente prestadas</span>
			<p class="mt-1 text-2xl font-bold text-amber-900">{summary.prestado}</p>
		</div>
		<div class="rounded-2xl border border-orange-200 bg-orange-50/60 p-4 shadow-xs">
			<span class="text-xs font-medium text-orange-800">En mantenimiento</span>
			<p class="mt-1 text-2xl font-bold text-orange-900">{summary.mantenimiento}</p>
		</div>
	</div>

	<!-- Tabs -->
	<div class="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-3">
		<div class="flex gap-2">
			<button
				type="button"
				onclick={() => (activeTab = 'loans')}
				class={`inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-sm font-semibold ${
					activeTab === 'loans'
						? 'bg-indigo-600 text-white'
						: 'bg-white text-slate-700 border border-slate-200 hover:bg-slate-50'
				}`}
			>
				<RotateCcw class="h-4 w-4" />
				Préstamos y Devoluciones
			</button>
			<button
				type="button"
				onclick={() => (activeTab = 'catalog')}
				class={`inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-sm font-semibold ${
					activeTab === 'catalog'
						? 'bg-indigo-600 text-white'
						: 'bg-white text-slate-700 border border-slate-200 hover:bg-slate-50'
				}`}
			>
				<Laptop class="h-4 w-4" />
				Catálogo de Hardware
			</button>
		</div>

		<div class="flex items-center gap-2">
			<input
				type="text"
				bind:value={search}
				placeholder="Buscar etiqueta, pieza o empleado..."
				onkeydown={(e) => e.key === 'Enter' && loadAll()}
				class="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
			/>
			<button
				type="button"
				onclick={loadAll}
				class="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
			>
				Buscar
			</button>
		</div>
	</div>

	{#if returningLoan}
		<form
			onsubmit={handleConfirmReturn}
			class="space-y-4 rounded-2xl border border-indigo-200 bg-indigo-50/70 p-5 shadow-xs"
		>
			<div class="flex items-center justify-between">
				<h2 class="text-base font-semibold text-indigo-950">
					Registrar devolución: {returningLoan.hardware_asset_tag} ({returningLoan.hardware_name})
				</h2>
				<button
					type="button"
					onclick={() => (returningLoan = null)}
					class="text-xs font-medium text-slate-600 hover:underline"
				>
					Cancelar
				</button>
			</div>
			<p class="text-xs text-indigo-900">
				Retirado por <strong>{returningLoan.borrower_name}</strong> ({returningLoan.borrower_department})
				el {formatDateTime(returningLoan.loaned_at)}.
			</p>
			<div class="grid gap-4 sm:grid-cols-3">
				<div class="sm:col-span-2">
					<label for="ret-notes" class="mb-1 block text-xs font-medium text-slate-700">
						Observaciones de devolución
					</label>
					<input
						id="ret-notes"
						type="text"
						bind:value={returnNotes}
						placeholder="Ej. Completo, sin daños / cable desgastado..."
						class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
					/>
				</div>
				<div>
					<label for="ret-status" class="mb-1 block text-xs font-medium text-slate-700">
						Estado de la pieza
					</label>
					<select
						id="ret-status"
						bind:value={returnNextStatus}
						class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
					>
						<option value="disponible">Disponible</option>
						<option value="mantenimiento">Enviar a mantenimiento</option>
						<option value="baja">Dar de baja</option>
					</select>
				</div>
			</div>
			<div class="flex justify-end">
				<button
					type="submit"
					disabled={processingReturn}
					class="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-700"
				>
					<CheckCircle2 class="h-4 w-4" />
					{processingReturn ? 'Guardando...' : 'Confirmar devolución'}
				</button>
			</div>
		</form>
	{/if}

	{#if activeTab === 'loans'}
		<div class="grid gap-6 lg:grid-cols-3">
			<!-- Lista de préstamos -->
			<div class="space-y-4 lg:col-span-2">
				<div class="flex items-center gap-2">
					<button
						type="button"
						onclick={() => {
							loanFilter = 'active';
							loadAll();
						}}
						class={`rounded-full px-3 py-1 text-xs font-semibold ${
							loanFilter === 'active' ? 'bg-amber-100 text-amber-900' : 'bg-slate-200 text-slate-700'
						}`}
					>
						Sin devolver
					</button>
					<button
						type="button"
						onclick={() => {
							loanFilter = 'returned';
							loadAll();
						}}
						class={`rounded-full px-3 py-1 text-xs font-semibold ${
							loanFilter === 'returned' ? 'bg-emerald-100 text-emerald-900' : 'bg-slate-200 text-slate-700'
						}`}
					>
						Devueltos
					</button>
					<button
						type="button"
						onclick={() => {
							loanFilter = 'all';
							loadAll();
						}}
						class={`rounded-full px-3 py-1 text-xs font-semibold ${
							loanFilter === 'all' ? 'bg-indigo-100 text-indigo-900' : 'bg-slate-200 text-slate-700'
						}`}
					>
						Todos
					</button>
				</div>

				<div class="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs">
					{#if loading}
						<div class="p-6 text-center text-sm text-slate-500">Cargando préstamos...</div>
					{:else if loans.length === 0}
						<div class="p-6 text-center text-sm text-slate-500">No hay préstamos en esta vista.</div>
					{:else}
						<div class="overflow-x-auto">
							<table class="min-w-full divide-y divide-slate-200 text-left text-sm">
								<thead class="bg-slate-50 text-xs font-semibold uppercase text-slate-500">
									<tr>
										<th class="px-4 py-3">Pieza</th>
										<th class="px-4 py-3">Empleado</th>
										<th class="px-4 py-3">Prestado</th>
										<th class="px-4 py-3">Estado</th>
										<th class="px-4 py-3"></th>
									</tr>
								</thead>
								<tbody class="divide-y divide-slate-100">
									{#each loans as loan}
										<tr class="hover:bg-slate-50/70">
											<td class="px-4 py-3">
												<p class="font-semibold text-slate-900">
													<span class="font-mono text-xs text-indigo-700">{loan.hardware_asset_tag}</span>
													· {loan.hardware_name}
												</p>
												<p class="text-xs text-slate-500">
													{loan.hardware_category}
													{#if loan.ticket_tracking_code}
														· Ticket {loan.ticket_tracking_code}
													{/if}
												</p>
											</td>
											<td class="px-4 py-3">
												<p class="text-slate-800">{loan.borrower_name}</p>
												<p class="text-xs text-slate-500">{loan.borrower_department}</p>
											</td>
											<td class="px-4 py-3 text-xs text-slate-600">
												<p>{formatDateTime(loan.loaned_at)}</p>
												{#if loan.expected_return_at && !loan.is_returned}
													<p class={isOverdue(loan) ? 'font-semibold text-rose-600' : 'text-slate-400'}>
														Est.: {formatDate(loan.expected_return_at)}
														{isOverdue(loan) ? '(Vencido)' : ''}
													</p>
												{/if}
											</td>
											<td class="px-4 py-3 text-xs">
												{#if loan.is_returned}
													<span class="inline-flex rounded-full bg-emerald-100 px-2.5 py-0.5 font-medium text-emerald-800">
														Devuelto {formatDate(loan.returned_at)}
													</span>
													{#if loan.return_notes}
														<p class="mt-1 text-[11px] text-slate-500">{loan.return_notes}</p>
													{/if}
												{:else}
													<span class="inline-flex rounded-full bg-amber-100 px-2.5 py-0.5 font-medium text-amber-800">
														En préstamo
													</span>
												{/if}
											</td>
											<td class="px-4 py-3 text-right">
												{#if !loan.is_returned}
													<button
														type="button"
														onclick={() => {
															returningLoan = loan;
															returnNotes = '';
															returnNextStatus = 'disponible';
														}}
														class="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
													>
														Marcar devuelto
													</button>
												{/if}
											</td>
										</tr>
									{/each}
								</tbody>
							</table>
						</div>
					{/if}
				</div>
			</div>

			<!-- Formulario nuevo préstamo -->
			<form
				onsubmit={handleCreateLoan}
				class="h-fit space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs"
			>
				<h2 class="text-sm font-semibold uppercase tracking-wide text-slate-700">
					Registrar Nuevo Préstamo
				</h2>

				<div>
					<label for="ln-item" class="mb-1 block text-xs font-medium text-slate-600">
						Pieza disponible *
					</label>
					<select
						id="ln-item"
						bind:value={loanItemId}
						required
						class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
					>
						<option value="">Seleccionar pieza...</option>
						{#each availableItems as item}
							<option value={String(item.id)}>
								{item.asset_tag} — {item.name}
							</option>
						{/each}
					</select>
				</div>

				<div>
					<label for="ln-user" class="mb-1 block text-xs font-medium text-slate-600">
						Empleado con perfil (opcional)
					</label>
					<select
						id="ln-user"
						bind:value={loanUserId}
						onchange={handleSelectBorrowerUser}
						class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
					>
						<option value="">Empleado sin perfil / ingreso manual</option>
						{#each users as u}
							<option value={String(u.id)}>{u.full_name} ({u.department})</option>
						{/each}
					</select>
				</div>

				<div>
					<label for="ln-bname" class="mb-1 block text-xs font-medium text-slate-600">
						Nombre quien retira *
					</label>
					<input
						id="ln-bname"
						type="text"
						required
						bind:value={loanBorrowerName}
						placeholder="Ej. Martín Sosa"
						class="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
					/>
				</div>

				<div>
					<label for="ln-bdept" class="mb-1 block text-xs font-medium text-slate-600">Sector *</label>
					<input
						id="ln-bdept"
						type="text"
						required
						bind:value={loanBorrowerDept}
						placeholder="Ej. Logística"
						class="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
					/>
				</div>

				<div>
					<label for="ln-ret" class="mb-1 block text-xs font-medium text-slate-600">
						Devolución estimada (opcional)
					</label>
					<input
						id="ln-ret"
						type="date"
						bind:value={loanExpectedReturn}
						class="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
					/>
				</div>

				<button
					type="submit"
					disabled={creatingLoan}
					class="w-full rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
				>
					{creatingLoan ? 'Registrando...' : 'Entregar en préstamo'}
				</button>
			</form>
		</div>
	{:else}
		<div class="grid gap-6 lg:grid-cols-3">
			<!-- Tabla catálogo -->
			<div class="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs lg:col-span-2">
				{#if items.length === 0}
					<div class="p-6 text-center text-sm text-slate-500">No hay piezas cargadas en el catálogo.</div>
				{:else}
					<div class="overflow-x-auto">
						<table class="min-w-full divide-y divide-slate-200 text-left text-sm">
							<thead class="bg-slate-50 text-xs font-semibold uppercase text-slate-500">
								<tr>
									<th class="px-4 py-3">Etiqueta</th>
									<th class="px-4 py-3">Pieza</th>
									<th class="px-4 py-3">Serie</th>
									<th class="px-4 py-3">Estado</th>
									<th class="px-4 py-3">Acción</th>
								</tr>
							</thead>
							<tbody class="divide-y divide-slate-100">
								{#each items as item}
									<tr class="hover:bg-slate-50/70">
										<td class="whitespace-nowrap px-4 py-3 font-mono text-xs font-semibold text-indigo-700">
											{item.asset_tag}
										</td>
										<td class="px-4 py-3">
											<p class="font-medium text-slate-900">{item.name}</p>
											<p class="text-xs text-slate-500">{item.category}</p>
										</td>
										<td class="px-4 py-3 text-xs text-slate-500">{item.serial_number ?? '—'}</td>
										<td class="px-4 py-3">
											<StatusBadge kind="hardware" value={item.status} />
										</td>
										<td class="px-4 py-3 text-xs">
											{#if item.status === 'disponible'}
												<button
													type="button"
													onclick={() => changeItemStatus(item, 'mantenimiento')}
													class="text-orange-700 hover:underline"
												>
													A mantenimiento
												</button>
											{:else if item.status === 'mantenimiento'}
												<button
													type="button"
													onclick={() => changeItemStatus(item, 'disponible')}
													class="text-emerald-700 hover:underline"
												>
													Marcar disponible
												</button>
											{/if}
										</td>
									</tr>
								{/each}
							</tbody>
						</table>
					</div>
				{/if}
			</div>

			<!-- Alta pieza hardware -->
			<form
				onsubmit={handleCreateItem}
				class="h-fit space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs"
			>
				<h2 class="flex items-center gap-2 text-sm font-semibold uppercase tracking-wide text-slate-700">
					<PackagePlus class="h-4 w-4 text-slate-500" />
					Nueva Pieza de Hardware
				</h2>

				<div>
					<label for="hw-tag" class="mb-1 block text-xs font-medium text-slate-600">
						Etiqueta de inventario *
					</label>
					<input
						id="hw-tag"
						type="text"
						required
						bind:value={newAssetTag}
						placeholder="Ej. HW-001"
						class="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm uppercase focus:border-indigo-500 focus:outline-none"
					/>
				</div>

				<div>
					<label for="hw-name" class="mb-1 block text-xs font-medium text-slate-600">Nombre / Modelo *</label>
					<input
						id="hw-name"
						type="text"
						required
						bind:value={newName}
						placeholder="Ej. Mouse Logitech M185"
						class="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
					/>
				</div>

				<div>
					<label for="hw-cat" class="mb-1 block text-xs font-medium text-slate-600">Categoría *</label>
					<select
						id="hw-cat"
						bind:value={newCategory}
						class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
					>
						<option value="Mouse">Mouse</option>
						<option value="Auricular">Auricular</option>
						<option value="Teclado">Teclado</option>
						<option value="Adaptador">Adaptador / Cable</option>
						<option value="Monitor">Monitor</option>
						<option value="Notebook">Notebook</option>
						<option value="Otro">Otro</option>
					</select>
				</div>

				<div>
					<label for="hw-sn" class="mb-1 block text-xs font-medium text-slate-600">N° de Serie</label>
					<input
						id="hw-sn"
						type="text"
						bind:value={newSerial}
						placeholder="Opcional"
						class="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
					/>
				</div>

				<div>
					<label for="hw-notes" class="mb-1 block text-xs font-medium text-slate-600">Notas</label>
					<input
						id="hw-notes"
						type="text"
						bind:value={newNotes}
						placeholder="Estado físico, accesorios..."
						class="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
					/>
				</div>

				<button
					type="submit"
					disabled={creatingItem}
					class="w-full rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
				>
					{creatingItem ? 'Guardando...' : 'Agregar al catálogo'}
				</button>
			</form>
		</div>
	{/if}
</div>
