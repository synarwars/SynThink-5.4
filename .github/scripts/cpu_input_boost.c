// SPDX-License-Identifier: GPL-2.0
/*
 * SynThink CPU Input Boost
 *
 * A short-lived CPUFreq minimum-frequency QoS vote on input activity.
 * It does not replace the active governor or write policy->min directly.
 */
#include <linux/atomic.h>
#include <linux/cpu.h>
#include <linux/cpufreq.h>
#include <linux/input.h>
#include <linux/init.h>
#include <linux/errno.h>
#include <linux/jiffies.h>
#include <linux/kernel.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/pm_qos.h>
#include <linux/slab.h>
#include <linux/workqueue.h>

#define INPUT_BOOST_DURATION_MS 120
#define INPUT_BOOST_DEBOUNCE_MS 30
#define INPUT_BOOST_LITTLE_KHZ 960000
#define INPUT_BOOST_BIG_KHZ 1200000

struct input_boost_policy {
	struct cpufreq_policy *policy;
	struct freq_qos_request min_req;
	bool active;
};

static struct input_boost_policy boost_policies[NR_CPUS];
static DEFINE_MUTEX(input_boost_lock);
static struct work_struct boost_work;
static struct delayed_work restore_work;
static atomic_long_t last_boost_jiffies = ATOMIC_LONG_INIT(0);

static void input_boost_restore(struct work_struct *work)
{
	int cpu;

	mutex_lock(&input_boost_lock);
	for_each_possible_cpu(cpu) {
		struct input_boost_policy *slot = &boost_policies[cpu];

		if (slot->active)
			freq_qos_update_request(&slot->min_req, 0);
	}
	mutex_unlock(&input_boost_lock);
}

static void input_boost_apply(struct work_struct *work)
{
	int cpu;

	mutex_lock(&input_boost_lock);
	for_each_online_cpu(cpu) {
		struct cpufreq_policy *policy;
		struct input_boost_policy *slot;
		unsigned int boost_khz;
		int key, ret;

		policy = cpufreq_cpu_get(cpu);
		if (!policy)
			continue;

		key = policy->cpu;
		if (key < 0 || key >= NR_CPUS) {
			cpufreq_cpu_put(policy);
			continue;
		}

		slot = &boost_policies[key];
		boost_khz = policy->cpuinfo.max_freq > 1800000 ?
			INPUT_BOOST_BIG_KHZ : INPUT_BOOST_LITTLE_KHZ;
		boost_khz = clamp(boost_khz, policy->cpuinfo.min_freq,
				  policy->cpuinfo.max_freq);

		if (!slot->active) {
			ret = freq_qos_add_request(&policy->constraints,
						   &slot->min_req,
						   FREQ_QOS_MIN, boost_khz);
			if (ret < 0) {
				cpufreq_cpu_put(policy);
				continue;
			}
			slot->policy = policy;
			slot->active = true;
		} else {
			cpufreq_cpu_put(policy);
			freq_qos_update_request(&slot->min_req, boost_khz);
		}
	}
	mutex_unlock(&input_boost_lock);

	mod_delayed_work(system_wq, &restore_work,
			 msecs_to_jiffies(INPUT_BOOST_DURATION_MS));
}

static void input_boost_event(struct input_handle *handle,
			      unsigned int type, unsigned int code, int value)
{
	unsigned long now, old;

	if (type != EV_SYN || code != SYN_REPORT)
		return;

	now = jiffies;
	for (;;) {
		old = atomic_long_read(&last_boost_jiffies);
		if (time_before(now, old + msecs_to_jiffies(INPUT_BOOST_DEBOUNCE_MS)))
			return;
		if (atomic_long_cmpxchg(&last_boost_jiffies, old, now) == old)
			break;
	}
	schedule_work(&boost_work);
}

static int input_boost_connect(struct input_handler *handler,
			       struct input_dev *dev,
			       const struct input_device_id *id)
{
	struct input_handle *handle;
	bool is_touchscreen, has_keys;
	int ret;

	/*
	 * Attach only to touch-capable absolute devices or key devices.
	 * Do not subscribe to accelerometers, gyroscopes or other sensor
	 * input devices that can emit SYN_REPORT continuously in the background.
	 */
	is_touchscreen = test_bit(EV_ABS, dev->evbit) &&
		(test_bit(ABS_MT_POSITION_X, dev->absbit) ||
		 test_bit(ABS_X, dev->absbit));
	has_keys = test_bit(EV_KEY, dev->evbit);
	if (!is_touchscreen && !has_keys)
		return -ENODEV;

	handle = kzalloc(sizeof(*handle), GFP_KERNEL);
	if (!handle)
		return -ENOMEM;

	handle->dev = dev;
	handle->handler = handler;
	handle->name = "synthink_cpu_input_boost";

	ret = input_register_handle(handle);
	if (ret)
		goto err_free;

	ret = input_open_device(handle);
	if (ret)
		goto err_unregister;

	pr_debug("cpu_input_boost: attached to %s\n", dev->name);
	return 0;

err_unregister:
	input_unregister_handle(handle);
err_free:
	kfree(handle);
	return ret;
}

static void input_boost_disconnect(struct input_handle *handle)
{
	input_close_device(handle);
	input_unregister_handle(handle);
	kfree(handle);
}

static const struct input_device_id input_boost_ids[] = {
	{ .driver_info = 1 },
	{ },
};

static struct input_handler input_boost_handler = {
	.event		= input_boost_event,
	.connect	= input_boost_connect,
	.disconnect	= input_boost_disconnect,
	.name		= "synthink_cpu_input_boost",
	.id_table	= input_boost_ids,
};

static int __init input_boost_init(void)
{
	int ret;

	INIT_WORK(&boost_work, input_boost_apply);
	INIT_DELAYED_WORK(&restore_work, input_boost_restore);
	ret = input_register_handler(&input_boost_handler);
	if (ret)
		pr_err("cpu_input_boost: input handler registration failed: %d\n",
		       ret);
	else
		pr_info("SynThink CPU Input Boost enabled (little=%uMHz big=%uMHz duration=%ums)\n",
			INPUT_BOOST_LITTLE_KHZ / 1000,
			INPUT_BOOST_BIG_KHZ / 1000,
			INPUT_BOOST_DURATION_MS);
	return ret;
}
late_initcall(input_boost_init);

static void __exit input_boost_exit(void)
{
	int cpu;

	input_unregister_handler(&input_boost_handler);
	cancel_work_sync(&boost_work);
	cancel_delayed_work_sync(&restore_work);

	mutex_lock(&input_boost_lock);
	for_each_possible_cpu(cpu) {
		struct input_boost_policy *slot = &boost_policies[cpu];

		if (!slot->active)
			continue;
		freq_qos_remove_request(&slot->min_req);
		cpufreq_cpu_put(slot->policy);
		slot->active = false;
		slot->policy = NULL;
	}
	mutex_unlock(&input_boost_lock);
}
module_exit(input_boost_exit);

MODULE_DESCRIPTION("SynThink bounded CPU input boost for Qualcomm SDM845");
MODULE_LICENSE("GPL");
