-- Runs every test under ServerStorage.UnitTest.Cases. During Play, on the server:
-- require(game.ServerStorage.UnitTest.RunUnitTest)()
local expect = {}

local function same(a, b)
	if type(a) ~= "table" or type(b) ~= "table" then
		return a == b
	end
	for key, value in a do
		if not same(value, b[key]) then return false end
	end
	for key in b do
		if a[key] == nil then return false end
	end
	return true
end

function expect.equal(actual, expected)
	if actual ~= expected then
		error(`expected {expected}, got {actual}`, 2)
	end
end
function expect.truthy(value)
	if not value then error(`expected truthy, got {value}`, 2) end
end
function expect.falsy(value)
	if value then error(`expected falsy, got {value}`, 2) end
end
function expect.deepEqual(actual, expected)
	if not same(actual, expected) then error("tables are not deeply equal", 2) end
end

return function()
	local totals = { passed = 0, failed = 0, failures = {} }
	for _, module in script.Parent.Cases:GetChildren() do
		require(module)({
			expect = expect,
			test = function(name, run)
				local ok, message = pcall(run)
				if ok then
					totals.passed += 1
				else
					totals.failed += 1
					table.insert(totals.failures, `{module.Name} > {name}: {message}`)
					warn(`[FAIL] {module.Name} > {name}: {message}`)
				end
			end,
		})
	end
	print(`[SUMMARY] {totals.passed} passed, {totals.failed} failed`)
	return totals
end
